from django.urls import path
from . import views
from .directory import directory

app_name = "guests"
urlpatterns = [
    path("", directory, name="list"),
    path("new/", views.edit, name="create"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/edit/", views.edit, name="edit"),
    path("<int:pk>/delete/", views.delete, name="delete"),
]
