# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib.auth.decorators import login_required
# from .models import Address, Order, OrderItem
# from cart.models import CartItem
# from django.db import transaction
# from decimal import Decimal
# from django.conf import settings
# import stripe
# from django.http import HttpResponseRedirect

# @login_required
# def checkout(request):
#     if request.method == "POST":
#         # very simple address capture (or first address)
#         addr, _ = Address.objects.get_or_create(
#             user=request.user,
#             line1=request.POST.get("line1","123 Demo St"),
#             defaults={"city": request.POST.get("city","Dublin"), "country": request.POST.get("country","Ireland"), "postal_code": request.POST.get("postal_code","D01")}
#         )
#         items = CartItem.objects.filter(user=request.user).select_related("product")
#         if not items:
#             return redirect("cart_detail")
#         with transaction.atomic():
#             order = Order.objects.create(user=request.user, address=addr, status="processing")
#             total = Decimal("0.00")
#             for it in items:
#                 OrderItem.objects.create(order=order, product=it.product, quantity=it.quantity, price=it.product.price)
#                 total += it.product.price * it.quantity
#             order.total_amount = total
#             order.save()
#             items.delete()
#         return redirect("order_complete", order_id=order.id)
#     return render(request, "orders/checkout.html")

# @login_required
# def order_complete(request, order_id):
#     order = get_object_or_404(Order, id=order_id, user=request.user)
#     return render(request, "orders/order_complete.html", {"order": order})

# @login_required
# def track_order(request, order_id):
#     order = get_object_or_404(Order, id=order_id, user=request.user)
#     return render(request, "orders/order_track.html", {"order": order})


# def _stripe_enabled():
#     return bool(getattr(settings, "STRIPE_SECRET_KEY", ""))

# @login_required
# def stripe_checkout(request):
#     if not _stripe_enabled():
#         return redirect("checkout")
#     stripe.api_key = settings.STRIPE_SECRET_KEY
#     items = CartItem.objects.filter(user=request.user).select_related("product")
#     if not items:
#         return redirect("cart_detail")
#     # Create pending order to attach to session
#     addr, _ = Address.objects.get_or_create(user=request.user, line1="123 Demo St", city="Dublin", country="Ireland", postal_code="D01")
#     order = Order.objects.create(user=request.user, address=addr, status="pending")
#     total = Decimal("0.00")
#     line_items = []
#     for it in items:
#         price_cents = int(it.product.price * 100)
#         line_items.append({
#             "price_data": {
#                 "currency": "eur",
#                 "product_data": {"name": it.product.name},
#                 "unit_amount": price_cents,
#             },
#             "quantity": it.quantity,
#         })
#         total += it.product.price * it.quantity
#     order.total_amount = total
#     order.save()
#     items.delete()
#     success_url = request.build_absolute_uri(f"/orders/stripe/success/{order.id}/")
#     cancel_url = request.build_absolute_uri(f"/orders/stripe/cancel/{order.id}/")
#     session = stripe.checkout.Session.create(
#         payment_method_types=["card"],
#         mode="payment",
#         line_items=line_items,
#         success_url=success_url,
#         cancel_url=cancel_url,
#     )
#     return HttpResponseRedirect(session.url, status=303)

# @login_required
# def stripe_success(request, order_id):
#     order = get_object_or_404(Order, id=order_id, user=request.user)
#     # In production, verify via webhook. Here we mark as processing.
#     order.status = "processing"
#     order.save()
#     return render(request, "orders/stripe_success.html", {"order": order})

# @login_required
# def stripe_cancel(request, order_id):
#     order = get_object_or_404(Order, id=order_id, user=request.user)
#     # Return items to cart? For demo we just show cancel.
#     return render(request, "orders/stripe_cancel.html", {"order": order})
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseRedirect
from django.conf import settings
from decimal import Decimal

from .models import Address, Order, OrderItem
from cart.models import CartItem

import stripe


# ------------------------------
# Checkout (demo, no card needed)
# ------------------------------
@login_required
def checkout(request):
    """
    Simple checkout that:
    - captures/uses an address
    - creates an Order from the user's cart
    - clears the cart
    """
    if request.method == "POST":
        # Capture address (update-or-create by (user, line1))
        line1 = request.POST.get("line1", "123 Demo St").strip()
        city = request.POST.get("city", "Dublin").strip()
        country = request.POST.get("country", "Ireland").strip()
        postal_code = request.POST.get("postal_code", "D01").strip()

        addr, _ = Address.objects.get_or_create(
            user=request.user,
            line1=line1,
            defaults={"city": city, "country": country, "postal_code": postal_code},
        )

        items = list(CartItem.objects.filter(user=request.user).select_related("product"))
        if not items:
            return redirect("cart_detail")

        with transaction.atomic():
            order = Order.objects.create(user=request.user, address=addr, status="processing")
            total = Decimal("0.00")
            for it in items:
                OrderItem.objects.create(
                    order=order, product=it.product, quantity=it.quantity, price=it.product.price
                )
                total += it.product.price * it.quantity
            order.total_amount = total
            order.save()
            CartItem.objects.filter(user=request.user).delete()

        return redirect("order_complete", order_id=order.id)

    # GET: render the form
    return render(request, "orders/checkout.html")


@login_required
def order_complete(request, order_id: int):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "orders/order_complete.html", {"order": order})


# --------------------------------
# Tracking (friendlier permissions)
# --------------------------------
def track_lookup(request):
    """
    Tiny form to enter an Order ID and jump to the tracking page.
    Works even if not logged-in (demo convenience).
    """
    if request.method == "POST":
        oid = (request.POST.get("order_id") or "").strip()
        if oid.isdigit():
            return redirect("track_order", order_id=int(oid))
        return render(request, "orders/track_lookup.html", {"error": "Enter a valid numeric Order ID."})
    return render(request, "orders/track_lookup.html")


def track_order(request, order_id: int):
    """
    Track order by ID.
      - Staff: can see any order
      - Authenticated non-staff: can see their orders
      - Anonymous: can view by ID (basic demo)
    Renders your existing template: orders/order_track.html
    """
    qs = Order.objects.all()
    if request.user.is_authenticated and not request.user.is_staff:
        qs = qs.filter(user=request.user)

    order = get_object_or_404(qs, id=order_id)

    # Progress helper for the UI (optional to use in template)
    steps = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
    ]
    current_idx = next((i for i, (k, _) in enumerate(steps) if k == order.status), 0)

    return render(
        request,
        "orders/order_track.html",
        {"order": order, "steps": steps, "current_idx": current_idx},
    )


# ----------------
# Stripe utilities
# ----------------
def _stripe_enabled():
    return bool(getattr(settings, "STRIPE_SECRET_KEY", ""))


# -----------------
# Stripe Checkout
# -----------------
@login_required
def stripe_checkout(request):
    """
    Creates a Stripe Checkout Session and a pending Order.
    If Stripe isn't configured or an error occurs, falls back to demo checkout.
    """
    if not _stripe_enabled():
        return redirect("checkout")

    items = list(CartItem.objects.filter(user=request.user).select_related("product"))
    if not items:
        return redirect("cart_detail")

    # Ensure we have an address (use a default if none posted)
    addr, _ = Address.objects.get_or_create(
        user=request.user,
        line1="123 Demo St",
        defaults={"city": "Dublin", "country": "Ireland", "postal_code": "D01"},
    )

    # Build the order and Stripe line items
    order = Order.objects.create(user=request.user, address=addr, status="pending")
    total = Decimal("0.00")
    line_items = []
    for it in items:
        price_cents = int(it.product.price * 100)
        line_items.append({
            "price_data": {
                "currency": "eur",
                "product_data": {"name": it.product.name},
                "unit_amount": price_cents,
            },
            "quantity": it.quantity,
        })
        total += it.product.price * it.quantity

    order.total_amount = total
    order.save()

    # Clear the cart only after creating the order
    CartItem.objects.filter(user=request.user).delete()

    stripe.api_key = settings.STRIPE_SECRET_KEY
    success_url = request.build_absolute_uri(f"/orders/stripe/success/{order.id}/")
    cancel_url = request.build_absolute_uri(f"/orders/stripe/cancel/{order.id}/")

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            mode="payment",
            line_items=line_items,
            success_url=success_url,
            cancel_url=cancel_url,
        )
        return HttpResponseRedirect(session.url, status=303)
    except Exception:
        # If Stripe fails, put the items back into 'processing' demo order experience
        order.status = "processing"
        order.save()
        return redirect("order_complete", order_id=order.id)


@login_required
def stripe_success(request, order_id: int):
    """
    Success return from Stripe Checkout.
    (For production, verify via webhook; here we mark as 'processing'.)
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order.status = "processing"
    order.save()
    return render(request, "orders/stripe_success.html", {"order": order})


@login_required
def stripe_cancel(request, order_id: int):
    """
    Cancel return from Stripe Checkout.
    """
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "orders/stripe_cancel.html", {"order": order})
