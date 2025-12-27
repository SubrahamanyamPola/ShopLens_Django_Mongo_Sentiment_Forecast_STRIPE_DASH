from django.contrib import admin
from .models import Address, Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ("product", "quantity", "price")
    readonly_fields = ()

def export_orders_csv(modeladmin, request, queryset):
    from utils.admin_exports import queryset_to_csv_response
    cols = ["id", "user__username", "status", "total_amount", "created_at", "address__line1", "address__city", "address__country"]
    return queryset_to_csv_response(queryset, filename="orders.csv", columns=cols)
export_orders_csv.short_description = "Export selected orders to CSV"

def mark_shipped(modeladmin, request, queryset):
    n = queryset.update(status="shipped")
    modeladmin.message_user(request, f"Marked {n} order(s) as shipped.")
mark_shipped.short_description = "Mark as shipped"

def mark_delivered(modeladmin, request, queryset):
    n = queryset.update(status="delivered")
    modeladmin.message_user(request, f"Marked {n} order(s) as delivered.")
mark_delivered.short_description = "Mark as delivered"

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("user", "line1", "city", "country", "postal_code")
    search_fields = ("user__username", "line1", "city", "country", "postal_code")

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "total_amount", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("id", "user__username")
    date_hierarchy = "created_at"
    inlines = [OrderItemInline]
    actions = [mark_shipped, mark_delivered, export_orders_csv]

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product", "quantity", "price")
    list_filter = ("product__category",)
    search_fields = ("order__id", "product__name")
