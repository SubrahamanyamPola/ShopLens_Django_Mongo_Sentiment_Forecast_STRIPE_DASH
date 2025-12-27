from django.urls import path
from . import views
urlpatterns = [
    path("", views.home, name="home"),
    path("c/<slug:slug>/", views.category_view, name="category"),
    path("p/<slug:slug>/", views.product_detail, name="product_detail"),
]
