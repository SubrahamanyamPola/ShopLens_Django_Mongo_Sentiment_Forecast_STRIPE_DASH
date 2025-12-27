# -*- coding: utf-8 -*-
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from catalog.models import Category, Product, Review
from orders.models import Address, Order, OrderItem
from decimal import Decimal
from django.utils.text import slugify
import random
import datetime as dt

PRODUCTS = [
    {
        "name": "Aquila Noise-Cancelling Headphones",
        "category": "Electronics",
        "price": 129.99,
        "image": "https://picsum.photos/seed/headphones/600/400",
    },
    {
        "name": "Zephyr Smartwatch Series 3",
        "category": "Electronics",
        "price": 199.00,
        "image": "https://picsum.photos/seed/watch/600/400",
    },
    {
        "name": "Nimbus 13-inch Ultrabook",
        "category": "Electronics",
        "price": 899.00,
        "image": "https://picsum.photos/seed/laptop/600/400",
    },
    {
        "name": "Aurora LED Desk Lamp",
        "category": "Home",
        "price": 39.99,
        "image": "https://picsum.photos/seed/lamp/600/400",
    },
    {
        "name": "Evergreen Ceramic Planter",
        "category": "Home",
        "price": 24.50,
        "image": "https://picsum.photos/seed/plant/600/400",
    },
    {
        "name": "Atlas Backpack 28L",
        "category": "Sports",
        "price": 79.00,
        "image": "https://picsum.photos/seed/bag/600/400",
    },
    {
        "name": "Pulse Fitness Tracker",
        "category": "Sports",
        "price": 59.99,
        "image": "https://picsum.photos/seed/fitness/600/400",
    },
]

# Varied, human-like descriptions so everything doesn’t read the same
DESC_TEMPLATES = {
    "Electronics": [
        "{name} pairs crisp, balanced audio with everyday comfort. Tuned for long listening and built with reliable materials, it’s the easy upgrade for work and playlists.",
        "Stay connected and on time with {name}. Thoughtful health tracking, smooth notifications, and a bright display keep you in the loop without pulling out your phone.",
        "{name} is a slim, travel-friendly machine that boots fast and keeps cool. A sharp display and responsive keyboard make study and work feel effortless.",
    ],
    "Home": [
        "{name} adds a warm, focused glow for reading or late-night projects. Minimal lines, adjustable neck — a small upgrade that makes a big difference.",
        "Bring a little green indoors with {name}. Its clean ceramic finish fits modern or classic spaces and wipes down in seconds.",
    ],
    "Sports": [
        "Carry more and move better with {name}. Padded straps, sturdy zips, and smart pockets keep your gear tidy from lecture hall to gym.",
        "{name} helps you build consistent habits with daily steps, sleep snapshots, and gentle reminders — simple insights, real progress.",
    ],
}

def nice_description(p):
    name = p["name"]
    cat  = p["category"]
    options = DESC_TEMPLATES.get(cat, [
        "{name} is thoughtfully built for daily use — dependable, simple, and ready to go.",
    ])
    # Pick a template, fill in {name}
    return random.choice(options).format(name=name)

class Command(BaseCommand):
    help = "Load sample categories, products, reviews, and historical orders"

    def handle(self, *args, **kwargs):
        # 1) Demo user
        user, _ = User.objects.get_or_create(username="demo", defaults={"email": "demo@example.com"})
        user.set_password("demo1234")
        user.save()

        # 2) Categories
        cat_map = {}
        for c in sorted({p["category"] for p in PRODUCTS}):
            cat, _ = Category.objects.get_or_create(name=c, defaults={"slug": slugify(c)})
            cat_map[c] = cat

        # 3) Products (with nicer descriptions)
        prod_objs = []
        for p in PRODUCTS:
            base_slug = slugify(p["name"])
            slug = base_slug
            i = 2
            while Product.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{i}"
                i += 1

            obj, _ = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": p["name"],
                    "category": cat_map[p["category"]],
                    "price": Decimal(str(p["price"])),
                    "description": nice_description(p),
                    "image_url": p["image"],
                },
            )
            prod_objs.append(obj)

        # 4) Reviews (slightly skewed positive, but with mix of neutral/negative)
        REVIEWS_POS = [
            "Absolutely love it! Great quality and value.",
            "Exceeded my expectations, highly recommend.",
            "Works perfectly, battery lasts long.",
            "Fantastic build and sleek design!",
        ]
        REVIEWS_NEG = [
            "Disappointed, stopped working within a week.",
            "Poor quality for the price.",
            "Battery life is terrible, not as advertised.",
            "Arrived damaged and support was slow.",
        ]
        REVIEWS_NEU = [
            "It's okay, does the job.",
            "Average product, neither good nor bad.",
            "Decent for casual use.",
        ]

        random.seed(42)
        for prod in prod_objs:
            for _ in range(random.randint(4, 8)):
                bucket = random.choice(["pos", "neg", "neu", "pos", "pos"])
                if bucket == "pos":
                    text = random.choice(REVIEWS_POS)
                    rating = random.choice([4, 5])
                elif bucket == "neg":
                    text = random.choice(REVIEWS_NEG)
                    rating = random.choice([1, 2])
                else:
                    text = random.choice(REVIEWS_NEU)
                    rating = 3
                Review.objects.create(product=prod, user=user, rating=rating, text=text)

        # 5) Historical orders (~24 months) with varied quantities (so not all 1s)
        addr, _ = Address.objects.get_or_create(
            user=user, line1="123 Demo St", city="Dublin", country="Ireland", postal_code="D01"
        )

        base_month = (dt.date.today().replace(day=1) - dt.timedelta(days=730))
        current = dt.date(base_month.year, base_month.month, 1)

        for _month in range(24):
            # 2–5 orders per month; each order buys 1–3 random products with qty 1–3
            for _ in range(random.randint(2, 5)):
                order = Order.objects.create(
                    user=user,
                    address=addr,
                    status=random.choice(["delivered", "shipped", "processing", "pending"]),
                )
                total = Decimal("0.00")
                for it in random.sample(prod_objs, random.randint(1, 3)):
                    qty = random.randint(1, 3)
                    OrderItem.objects.create(order=order, product=it, quantity=qty, price=it.price)
                    total += it.price * qty
                order.total_amount = total
                order.created_at = dt.datetime(current.year, current.month, random.randint(1, 28), 12, 0, 0)
                order.save()

            # next month
            if current.month == 12:
                current = dt.date(current.year + 1, 1, 1)
            else:
                current = dt.date(current.year, current.month + 1, 1)

        self.stdout.write(self.style.SUCCESS("Sample data loaded. Username: demo / Password: demo1234"))
