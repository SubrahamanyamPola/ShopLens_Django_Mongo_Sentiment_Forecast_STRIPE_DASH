from django.db import models
from django.contrib.auth.models import User
from catalog.models import Product
from django.conf import settings
from utils.mongo import upsert

class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    line1 = models.CharField(max_length=200)
    line2 = models.CharField(max_length=200, blank=True, null=True)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.line1}, {self.city}"
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if getattr(settings, "MIRROR_TO_MONGO", True):
            upsert("addresses", {
                "id": self.id, "user_id": self.user_id, "line1": self.line1, "line2": self.line2,
                "city": self.city, "country": self.country, "postal_code": self.postal_code
            }, key=("id",))

ORDER_STATUS = [
    ("pending","Pending"),
    ("processing","Processing"),
    ("shipped","Shipped"),
    ("delivered","Delivered"),
]

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=ORDER_STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} ({self.user.username})"
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if getattr(settings, "MIRROR_TO_MONGO", True):
            upsert("orders", {
                "id": self.id, "user_id": self.user_id, "address_id": self.address_id,
                "total_amount": float(self.total_amount), "status": self.status,
                "created_at": self.created_at.isoformat() if self.created_at else None
            }, key=("id",))

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if getattr(settings, "MIRROR_TO_MONGO", True):
            upsert("order_items", {
                "id": self.id, "order_id": self.order_id, "product_id": self.product_id,
                "quantity": self.quantity, "price": float(self.price)
            }, key=("id",))
