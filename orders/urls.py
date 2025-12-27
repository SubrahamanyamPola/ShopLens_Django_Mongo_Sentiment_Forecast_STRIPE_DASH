from django.urls import path
from . import views

urlpatterns = [
    path('stripe/checkout/', views.stripe_checkout, name='stripe_checkout'),
    path('stripe/success/<int:order_id>/', views.stripe_success, name='stripe_success'),
    path('stripe/cancel/<int:order_id>/', views.stripe_cancel, name='stripe_cancel'),

    path('checkout/', views.checkout, name='checkout'),
    path('complete/<int:order_id>/', views.order_complete, name='order_complete'),

    # NEW lookup page (no ID required)
    path('track/', views.track_lookup, name='track_lookup'),

    path('track/<int:order_id>/', views.track_order, name='track_order'),
]
