from django.conf import settings
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from utils.mongo import upsert

@receiver(post_save, sender=User)
def mirror_user_to_mongo(sender, instance, created, **kwargs):
    if not getattr(settings, "MIRROR_TO_MONGO", True):
        return
    doc = {
        "id": instance.id,
        "username": instance.username,
        "email": instance.email,
        "is_staff": instance.is_staff,
        "is_superuser": instance.is_superuser,
        "date_joined": instance.date_joined.isoformat(),
    }
    upsert("users", doc, key=("id",))
