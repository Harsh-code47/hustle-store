from decimal import Decimal

from .models import Product


class Cart:
    session_key = "cart"

    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.setdefault(self.session_key, {})

    def add(self, product_id, quantity=1):
        key = str(product_id)
        self.cart[key] = self.cart.get(key, 0) + int(quantity)
        self.save()

    def remove(self, product_id):
        self.cart.pop(str(product_id), None)
        self.save()

    def clear(self):
        self.session[self.session_key] = {}
        self.cart = self.session[self.session_key]
        self.save()

    def items(self):
        product_ids = self.cart.keys()
        products = Product.objects.filter(
            id__in=product_ids,
            is_active=True,
            product_type=Product.ProductType.EBOOK,
        )
        for product in products:
            quantity = self.cart[str(product.id)]
            yield {
                "product": product,
                "quantity": quantity,
                "line_total": product.price * quantity,
            }

    def total(self):
        return sum((item["line_total"] for item in self.items()), Decimal("0.00"))

    def count(self):
        return sum(self.cart.values())

    def save(self):
        self.session.modified = True
