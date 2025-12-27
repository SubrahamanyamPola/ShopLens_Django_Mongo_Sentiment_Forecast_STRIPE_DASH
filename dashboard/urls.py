from django.urls import path
from . import views
urlpatterns = [
    path("", views.mongo_admin, name="mongo_admin"),
]
