from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify
from catalog.models import Category, Product
from decimal import Decimal
import json, os

class Command(BaseCommand):
    help = "Import products from an Amazon metadata JSONL file (one JSON per line)."

    def add_arguments(self, parser):
        parser.add_argument("--file", type=str, default="data/amazon_meta_sample.json")

    def handle(self, *args, **opts):
        path = opts["file"]
        if not os.path.exists(path):
            raise CommandError(f"File not found: {path}")
        added = 0
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                obj = json.loads(line)
                title = obj.get("title") or obj.get("name")
                if not title:
                    continue
                category_name = (obj.get("category") or "Misc").split(">")[0].strip()
                price = obj.get("price")
                try:
                    price = Decimal(str(price).replace("$","").replace(",","")) if price else Decimal("9.99")
                except:
                    price = Decimal("9.99")
                cat, _ = Category.objects.get_or_create(name=category_name, defaults={"slug": slugify(category_name)})
                slug = slugify(title)[:50]
                Product.objects.get_or_create(slug=slug, defaults={
                    "name": title,
                    "category": cat,
                    "price": price,
                    "description": obj.get("description") or "Imported from Amazon metadata.",
                    "image_url": obj.get("image") or "https://picsum.photos/seed/import/600/400"
                })
                added += 1
        self.stdout.write(self.style.SUCCESS(f"Imported {added} products from {path}"))
