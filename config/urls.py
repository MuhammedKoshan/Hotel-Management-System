from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, include
from accounts import views

urlpatterns = [
    path("", views.home, name="home"),

    path("login/", LoginView.as_view(template_name="login.html"), name="login"),

    path("logout/", LogoutView.as_view(), name="logout"),

    path("workspace/<slug:area>/", views.workspace, name="workspace"),

    path("inventory/", include("inventory.urls")),
]