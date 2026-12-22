from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, include
from accounts import views
from inventory.api import room_summary

urlpatterns = [
    path("", views.home, name="home"),
    path("api/rooms/summary/", room_summary, name="room_summary"),

    path("login/", LoginView.as_view(template_name="login.html"), name="login"),

    path("logout/", LogoutView.as_view(), name="logout"),

    path("workspace/<slug:area>/", views.workspace, name="workspace"),

    path("guests/", include("stays.guest_urls")),
    path("reservations/", include("stays.reservation_urls")),
    path("inventory/", include("inventory.urls")),
]