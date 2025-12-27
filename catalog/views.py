from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Count
from django.contrib.auth.decorators import login_required
from .models import Category, Product, Review
from .forms import ReviewForm

# NEW: imports for per-product sales aggregation & forecasting
from orders.models import OrderItem
from collections import defaultdict
from utils.forecasting import forecast_series
import json


def home(request):
    cats = Category.objects.annotate(n=Count("products")).all()
    latest = Product.objects.order_by("-created_at")[:8]
    q = request.GET.get("q")
    if q:
        products = Product.objects.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        ).select_related("category")
        return render(request, "catalog/product_list.html", {"products": products, "query": q})
    return render(request, "home.html", {"categories": cats, "latest": latest})


def category_view(request, slug):
    cat = get_object_or_404(Category, slug=slug)
    products = cat.products.all()
    return render(request, "catalog/product_list.html", {"category": cat, "products": products})


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    reviews = product.reviews.select_related("user").order_by("-created_at")

    pos = reviews.filter(sentiment_label="positive").count()
    neu = reviews.filter(sentiment_label="neutral").count()
    neg = reviews.filter(sentiment_label="negative").count()

    # --- NEW: Monthly sales history for THIS product (units), then forecast ---
    sums = defaultdict(float)
    for oi in OrderItem.objects.select_related("order").filter(product=product):
        if oi.order and oi.order.created_at:
            key = oi.order.created_at.strftime("%Y-%m-01")
            # choose UNITS (quantity) to avoid “all ones” complaints; this varies by month
            sums[key] += float(oi.quantity)

    history = sorted(sums.items())  # list of (YYYY-MM-01, units)
    forecast = forecast_series(history, periods=6, freq="MS") if history else []

    # Build JSON-safe arrays for Chart.js
    hist_labels = [d for d, _ in history]
    hist_values = [v for _, v in history]
    fc_labels = [d for d, _ in forecast]
    fc_values = [v for _, v in forecast]

    chart_labels = hist_labels + fc_labels
    # Show history as solid line, forecast as a second (dashed) dataset
    chart_hist = hist_values
    chart_fc = [None] * len(hist_values) + fc_values  # aligns forecast after history

    # Review form
    form = None
    if request.user.is_authenticated:
        form = ReviewForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            rv = form.save(commit=False)
            rv.user = request.user
            rv.product = product
            rv.save()
            return redirect("product_detail", slug=slug)

    return render(request, "catalog/product_detail.html", {
        "product": product,
        "reviews": reviews,
        "counts": {"positive": pos, "neutral": neu, "negative": neg},
        "form": form,
        # NEW: chart payloads
        "sales_labels": json.dumps(chart_labels),
        "sales_hist": json.dumps(chart_hist),
        "sales_fc": json.dumps(chart_fc),
    })
