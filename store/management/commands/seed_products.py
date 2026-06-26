from django.core.management.base import BaseCommand

from store.models import Product


PRODUCTS = [
    {
        "title": "Python Ebook Starter Pack",
        "slug": "python-ebook-starter-pack",
        "product_type": Product.ProductType.EBOOK,
        "tagline": "A practical ebook bundle for Python fundamentals and project building.",
        "description": "A beginner-friendly digital pack for students who want concise notes, examples, and project prompts in one place.",
        "price": "299.00",
        "is_featured": True,
    },
    {
        "title": "Django Web Apps Handbook",
        "slug": "django-web-apps-handbook",
        "product_type": Product.ProductType.EBOOK,
        "tagline": "A project-based ebook for building Django apps with auth, admin, and payments.",
        "description": "A focused ebook for learners who want to understand Django by building useful web app features step by step.",
        "price": "699.00",
        "is_featured": True,
    },
    {
        "title": "Freelancer Business Ebook",
        "slug": "freelancer-business-ebook",
        "product_type": Product.ProductType.EBOOK,
        "tagline": "A practical guide to pricing, proposals, delivery, and client communication.",
        "description": "A concise ebook for creators and developers who want to turn skills into a sharper freelance business.",
        "price": "399.00",
        "is_featured": True,
    },
    {
        "title": "Deep Work Study Guide",
        "slug": "deep-work-study-guide",
        "product_type": Product.ProductType.EBOOK,
        "tagline": "A focused ebook for planning study blocks and building consistent momentum.",
        "description": "A productivity ebook designed for students and builders who want a cleaner weekly learning system.",
        "price": "249.00",
        "is_featured": False,
    },
]


class Command(BaseCommand):
    help = "Create sample products for local development."

    def handle(self, *args, **options):
        Product.objects.exclude(product_type=Product.ProductType.EBOOK).update(is_active=False)
        created = 0
        for data in PRODUCTS:
            _, was_created = Product.objects.update_or_create(slug=data["slug"], defaults=data)
            created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f"Seeded {created} new ebooks."))
