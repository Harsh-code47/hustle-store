import hmac
import hashlib

import razorpay
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, LoginForm, SignupForm
from .models import Order, OrderItem, Product, Wishlist


def home(request):
    featured = Product.objects.filter(
        is_active=True,
        is_featured=True,
        product_type=Product.ProductType.EBOOK,
    )[:6]
    latest = Product.objects.filter(is_active=True, product_type=Product.ProductType.EBOOK)[:8]
    return render(request, "store/home.html", {"featured": featured, "latest": latest})


def product_list(request):
    query = request.GET.get("q", "").strip()
    products = Product.objects.filter(is_active=True, product_type=Product.ProductType.EBOOK)
    if query:
        products = products.filter(
            Q(title__icontains=query)
            | Q(tagline__icontains=query)
            | Q(description__icontains=query)
        )
    return render(request, "store/product_list.html", {"products": products, "query": query})


def product_detail(request, slug):
    product = get_object_or_404(
        Product,
        slug=slug,
        is_active=True,
        product_type=Product.ProductType.EBOOK,
    )
    return render(request, "store/product_detail.html", {"product": product})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect(request.GET.get("next") or "home")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data["full_name"].strip()
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]
            first_name, _, last_name = full_name.partition(" ")
            user = get_user_model().objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect(request.GET.get("next") or "home")
    else:
        form = SignupForm()

    return render(request, "store/signup.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect(request.GET.get("next") or "home")

    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            password = form.cleaned_data["password"]
            user = authenticate(request, username=email, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, "Welcome back.")
                return redirect(request.GET.get("next") or "home")
            form.add_error(None, "Invalid email or password.")
    else:
        form = LoginForm()

    return render(request, "store/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    Cart(request).add(product.id)
    messages.success(request, f"{product.title} added to cart.")
    return redirect(request.POST.get("next") or "cart_detail")


@require_POST
def cart_remove(request, product_id):
    Cart(request).remove(product_id)
    return redirect("cart_detail")


def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart.html", {"cart_items": list(cart.items())})


def checkout(request):
    cart = Cart(request)
    cart_items = list(cart.items())
    if not cart_items:
        messages.info(request, "Add something to your cart before checkout.")
        return redirect("product_list")

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.info(request, "Please log in to continue to payment.")
            return redirect(f"{reverse('login')}?next={request.path}")

        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save(commit=False)
                order.user = request.user
                order.amount = cart.total()
                order.save()
                for item in cart_items:
                    OrderItem.objects.create(
                        order=order,
                        product=item["product"],
                        title=item["product"].title,
                        product_type=item["product"].product_type,
                        price=item["product"].price,
                        quantity=item["quantity"],
                    )

            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            amount_paise = int(order.amount * 100)
            razorpay_order = client.order.create(
                {
                    "amount": amount_paise,
                    "currency": settings.RAZORPAY_CURRENCY,
                    "payment_capture": 1,
                    "notes": {"order_id": str(order.id), "email": order.email},
                }
            )
            order.razorpay_order_id = razorpay_order["id"]
            order.save(update_fields=["razorpay_order_id", "updated_at"])
            return render(
                request,
                "store/payment.html",
                {
                    "order": order,
                    "razorpay_key_id": settings.RAZORPAY_KEY_ID,
                    "amount_paise": amount_paise,
                },
            )
    else:
        initial = {}
        if request.user.is_authenticated:
            full_name = request.user.get_full_name() or request.user.first_name
            initial = {"full_name": full_name, "email": request.user.email}
        form = CheckoutForm(initial=initial)

    return render(request, "store/checkout.html", {"form": form, "cart_items": cart_items})


@require_POST
def verify_payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, status=Order.Status.PENDING)
    payment_id = request.POST.get("razorpay_payment_id", "")
    razorpay_order_id = request.POST.get("razorpay_order_id", "")
    signature = request.POST.get("razorpay_signature", "")

    generated = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(),
        f"{razorpay_order_id}|{payment_id}".encode(),
        hashlib.sha256,
    ).hexdigest()

    if hmac.compare_digest(generated, signature) and razorpay_order_id == order.razorpay_order_id:
        order.status = Order.Status.PAID
        order.razorpay_payment_id = payment_id
        order.razorpay_signature = signature
        order.save()
        Cart(request).clear()
        return redirect("order_success", order_id=order.id)

    order.status = Order.Status.FAILED
    order.save(update_fields=["status", "updated_at"])
    messages.error(request, "Payment verification failed. Please contact support if money was deducted.")
    return redirect("checkout")


@login_required
def order_success(request, order_id):
    """Show successful order page."""
    order = get_object_or_404(Order, id=order_id, status=Order.Status.PAID)
    return render(request, "store/order_success.html", {"order": order})

@login_required
def dashboard_view(request):
    """User dashboard with profile summary and recent orders."""
    recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    return render(request, "store/dashboard.html", {"orders": recent_orders})

@login_required
def profile_view(request):
    """Simple profile page displaying user info."""
    return render(request, "store/profile.html", {"user": request.user})

@login_required
def wishlist_view(request):
    """Display the user's wishlist."""
    items = Wishlist.objects.filter(user=request.user).select_related('product')
    return render(request, "store/wishlist.html", {"wishlist_items": items})

@login_required
@require_POST
def add_to_wishlist(request, product_id):
    """Add a product to the user's wishlist."""
    product = get_object_or_404(Product, id=product_id, is_active=True)
    Wishlist.objects.get_or_create(user=request.user, product=product)
    messages.success(request, f"{product.title} added to your wishlist.")
    return redirect(request.POST.get("next") or "wishlist")

@login_required
@require_POST
def remove_from_wishlist(request, product_id):
    """Remove a product from the user's wishlist."""
    Wishlist.objects.filter(user=request.user, product_id=product_id).delete()
    messages.success(request, "Removed from your wishlist.")
    return redirect("wishlist")
