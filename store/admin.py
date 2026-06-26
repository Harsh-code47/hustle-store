from django.contrib import admin

from .models import Order, OrderItem, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "price", "is_featured", "is_active")
    list_filter = ("is_featured", "is_active")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "tagline")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "title", "product_type", "price", "quantity")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "amount", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("email", "razorpay_order_id", "razorpay_payment_id")
    inlines = [OrderItemInline]
