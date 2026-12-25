from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_safe

from .models import Guest
from .reservation_views import access, page


@access()
@require_safe
def directory(request):
    query = request.GET.get("q", "").strip()[:100]

    guests = Guest.objects.order_by(
        "last_name", "first_name", "pk"
    )

    # SQL injection protection: Django binds each term as a query parameter.
    # Keep field names fixed and pass user input only as lookup values.
    for term in query.split():
        guests = guests.filter(
            Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(phone__icontains=term)
            | Q(email__icontains=term)
        )

    rows = Paginator(guests, 20).get_page(request.GET.get("page"))
    return page(request, "guests", "Guest directory", rows=rows, query=query)
