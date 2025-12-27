# ShopLens (Django + MongoDB + Sentiment + Forecasting)

## Quick Start
1. Create & activate a virtualenv (Python 3.11 recommended).
2. Install deps:
   ```bash
   pip install -r requirements.txt
   ```
3. Start MongoDB locally (default URI: `mongodb://localhost:27017`).
4. Run migrations + load sample:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py load_sample_data
   ```
5. Create a superuser (for admin):
   ```bash
   python manage.py createsuperuser
   ```
6. Start server:
   ```bash
   python manage.py runserver
   ```

- Storefront: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## Notes
- Django uses SQLite internally for auth/admin. **All app data is mirrored to MongoDB** under DB `shoplens`:
  - Collections: `users`, `categories`, `products`, `reviews`, `orders`, `order_items`, `addresses`.
- Sentiment uses **VADER** (auto-downloads lexicon) and shows a donut chart with filters.
- Forecasting uses **pmdarima (auto_arima)** from historical orders.
