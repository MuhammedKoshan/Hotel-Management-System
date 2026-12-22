from django.urls import path
from . import views

app_name = "guests"
urlpatterns = [
    path("", views.directory, name="list"),
    path("new/", views.edit, name="create"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/edit/", views.edit, name="edit"),
    path("<int:pk>/delete/", views.delete, name="delete"),
]
