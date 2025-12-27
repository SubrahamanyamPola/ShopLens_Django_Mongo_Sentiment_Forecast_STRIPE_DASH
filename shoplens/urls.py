# shoplens/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Optional Mongo/metrics dashboard (keep only if you have this app)
    path('admin-mongo/', include('dashboard.urls')),

    path('admin/', admin.site.urls),

    # Storefront
    path('', include('catalog.urls')),
    path('accounts/', include('accounts.urls')),
    path('cart/', include('cart.urls')),
    path('orders/', include('orders.urls')),

    # Optional analytics routes (keep only if you have this app/urls)
    path('analytics/', include('analytics.urls')),
]

# Serve uploaded media (images) and, if needed, static files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # If you rely on STATIC_URL locally without `runserver` static handler:
    # urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
