from django.db import models
from django.contrib.auth.models import User
from catalog.models import Product
from django.conf import settings
from utils.mongo import upsert

class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user","product")

    def __str__(self):
        return f"{self.user.username} -> {self.product.name} x {self.quantity}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if getattr(settings, "MIRROR_TO_MONGO", True):
            upsert("cart_items", {
                "id": self.id, "user_id": self.user_id, "product_id": self.product_id,
                "quantity": self.quantity, "added_at": self.added_at.isoformat() if self.added_at else None
            }, key=("id",))
