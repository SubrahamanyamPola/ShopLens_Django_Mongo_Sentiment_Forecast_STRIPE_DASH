# catalog/models.py
from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
from django.urls import reverse

from utils.sentiment import score_text
from utils.mongo import upsert


# ---------- Category ----------
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if getattr(settings, "MIRROR_TO_MONGO", True):
            upsert(
                "categories",
                {"id": self.id, "name": self.name, "slug": self.slug},
                key=("id",),
            )


# ---------- Product ----------
class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products")

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)

    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, null=True)

    # NEW: local upload (use /admin to upload images)
    image = models.ImageField(upload_to="products/", blank=True, null=True)

    # Keep remote URL as a fallback
    image_url = models.URLField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def main_image(self) -> str:
        """
        Preferred image to display:
        1) uploaded file, 2) remote image_url, 3) static placeholder.
        """
        if self.image:
            try:
                return self.image.url
            except Exception:
                pass
        if self.image_url:
            return self.image_url
        return "/static/img/placeholder-product.jpg"

    def get_absolute_url(self):
        return reverse("product_detail", args=[self.slug])

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if getattr(settings, "MIRROR_TO_MONGO", True):
            doc = {
                "id": self.id,
                "category_id": self.category_id,
                "name": self.name,
                "slug": self.slug,
                "price": float(self.price),
                "description": self.description,
                # mirror the chosen image we actually use in the UI
                "image": self.main_image,
                "image_url": self.image_url,  # keep the raw url as well
                "created_at": self.created_at.isoformat() if self.created_at else None,
            }
            upsert("products", doc, key=("id",))


# ---------- Review ----------
class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    rating = models.PositiveIntegerField(default=5)  # 1–5
    text = models.TextField()

    sentiment_label = models.CharField(max_length=10, default="neutral")
    sentiment_compound = models.FloatField(default=0.0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Review({self.user.username} -> {self.product.name})"

    def save(self, *args, **kwargs):
        # compute sentiment before saving
        s = score_text(self.text or "")
        self.sentiment_label = s.get("label", "neutral")
        self.sentiment_compound = float(s.get("compound", 0.0))

        super().save(*args, **kwargs)

        if getattr(settings, "MIRROR_TO_MONGO", True):
            upsert(
                "reviews",
                {
                    "id": self.id,
                    "product_id": self.product_id,
                    "user_id": self.user_id,
                    "rating": int(self.rating),
                    "text": self.text,
                    "sentiment_label": self.sentiment_label,
                    "sentiment_compound": float(self.sentiment_compound),
                    "created_at": self.created_at.isoformat() if self.created_at else None,
                },
                key=("id",),
            )
