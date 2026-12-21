from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("room-types/", views.room_type_list, name="room_type_list"),
    path("room-types/create/", views.room_type_create, name="room_type_create"),
    path("room-types/<int:pk>/edit/", views.room_type_update, name="room_type_update"),
    path("room-types/<int:pk>/delete/", views.room_type_delete, name="room_type_delete"),
    path("rooms/", views.room_list, name="room_list"),
    path("rooms/create/", views.room_create, name="room_create"),
    path("rooms/<int:pk>/edit/", views.room_update, name="room_update"),
    path("rooms/<int:pk>/delete/", views.room_delete, name="room_delete"),
]
