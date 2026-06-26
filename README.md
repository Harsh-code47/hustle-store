# Hustle Store

A Django storefront for selling ebooks with Razorpay checkout.

## Setup

```bash
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_products
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Razorpay

Add your Razorpay test credentials to `.env`:

```env
RAZORPAY_KEY_ID=rzp_test_your_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret
```

The app creates a Razorpay order during checkout and verifies the payment signature on the server before marking an order as paid.

## Admin

Use `http://127.0.0.1:8000/admin/` to manage ebooks and orders.
