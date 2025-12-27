from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count
from .models import Category, Product, Review


# --- inlines ---
class ReviewInline(admin.TabularInline):
    model = Review
    extra = 0
    fields = ("user", "rating", "sentiment_label", "sentiment_compound", "text", "created_at")
    readonly_fields = ("sentiment_label", "sentiment_compound", "created_at")
    show_change_link = True


# --- admin actions ---
def export_products_csv(modeladmin, request, queryset):
    from utils.admin_exports import queryset_to_csv_response
    cols = ["id", "name", "slug", "category__name", "price", "created_at"]
    return queryset_to_csv_response(queryset, filename="products.csv", columns=cols)
export_products_csv.short_description = "Export selected products to CSV"


def recompute_selected_reviews(modeladmin, request, queryset):
    """
    Re-analyze sentiment for selected reviews (uses VADER).
    """
    from nltk.sentiment import SentimentIntensityAnalyzer
    import nltk
    try:
        nltk.data.find('sentiment/vader_lexicon.zip')
    except LookupError:
        nltk.download('vader_lexicon')
    sia = SentimentIntensityAnalyzer()
    n = 0
    for r in queryset:
        sc = sia.polarity_scores(r.text or "")
        r.sentiment_compound = sc.get("compound", 0.0)
        r.sentiment_label = "positive" if sc["compound"] >= 0.05 else ("negative" if sc["compound"] <= -0.05 else "neutral")
        r.save(update_fields=["sentiment_label", "sentiment_compound"])
        n += 1
    modeladmin.message_user(request, f"Recomputed sentiment for {n} review(s).")
recompute_selected_reviews.short_description = "Recompute sentiment for selected reviews"


def recompute_reviews_for_products(modeladmin, request, queryset):
    from nltk.sentiment import SentimentIntensityAnalyzer
    import nltk
    try:
        nltk.data.find('sentiment/vader_lexicon.zip')
    except LookupError:
        nltk.download('vader_lexicon')
    sia = SentimentIntensityAnalyzer()
    total = 0
    for p in queryset:
        for r in p.reviews.all():
            sc = sia.polarity_scores(r.text or "")
            r.sentiment_compound = sc.get("compound", 0.0)
            r.sentiment_label = "positive" if sc["compound"] >= 0.05 else ("negative" if sc["compound"] <= -0.05 else "neutral")
            r.save(update_fields=["sentiment_label", "sentiment_compound"])
            total += 1
    modeladmin.message_user(request, f"Recomputed sentiment for {total} review(s) across selected product(s).")
recompute_reviews_for_products.short_description = "Recompute reviews’ sentiment for selected products"


# --- ModelAdmins ---
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "product_count")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(pcount=Count("products"))

    def product_count(self, obj):
        return getattr(obj, "pcount", 0)
    product_count.short_description = "Products"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("thumb", "name", "category", "price", "created_at", "review_count")
    list_filter = ("category", "created_at")
    search_fields = ("name", "description", "category__name")
    date_hierarchy = "created_at"
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ReviewInline]
    actions = [export_products_csv, recompute_reviews_for_products]

    # Group image fields together so you can upload OR keep a URL
    fieldsets = (
        (None, {"fields": ("name", "slug", "category", "price", "description")}),
        ("Images", {"fields": ("image", "image_url")}),  # requires Product.image in your model
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(rcount=Count("reviews"))

    def review_count(self, obj):
        return getattr(obj, "rcount", 0)
    review_count.short_description = "Reviews"

    # --- Added function: show thumbnail in list_display ---
    def thumb(self, obj):
        """
        Renders a small square thumbnail using Product.main_image
        (prefers uploaded image, then image_url, then placeholder).
        """
        url = getattr(obj, "main_image", None) or ""
        if not url:
            return "-"
        return format_html(
            '<img src="{}" style="height:44px;width:44px;object-fit:cover;'
            'border-radius:6px;border:1px solid rgba(0,0,0,.08);" />', url
        )
    thumb.short_description = ""  # no column header


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "sentiment_label", "sentiment_compound", "created_at")
    list_filter = ("rating", "sentiment_label", "product__category", "created_at")
    search_fields = ("text", "user__username", "product__name")
    date_hierarchy = "created_at"
    actions = [recompute_selected_reviews]
