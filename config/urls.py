from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, include
from accounts import views
from accounts.staff import staff
from billing import views as bills
from housekeeping import views as cleaning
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

    path("staff/", staff, name="staff"),
    path("staff/<int:pk>/", staff, name="staff_edit"),
    path("services/", bills.catalog, name="catalog"),
    path("services/<int:pk>/", bills.catalog, name="service_edit"),
    path("reports/", bills.reports, name="reports"),
    path("invoices/", bills.invoices, name="invoices"),
    path("invoices/<int:pk>/", bills.invoices, name="invoice"),
    path("stays/<int:pk>/services/<int:item_id>/", bills.action, {"operation": "service"}, name="order"),
    path("housekeeping/", cleaning.queue, name="queue"),
    path("housekeeping/<int:pk>/assign/", cleaning.assign, name="assign"),
]
for operation in ("check-in", "checkout", "payment"):
    urlpatterns.append(path(f"stays/<int:pk>/{operation}/", bills.action, {"operation": operation}, name=operation))
for operation in ("start", "complete"):
    urlpatterns.append(path(f"housekeeping/<int:pk>/{operation}/", cleaning.update,
                            {"operation": operation}, name=operation))
