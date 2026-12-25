from django.urls import path
from . import reservation_views as views

app_name = 'reservations'
urlpatterns = [
    path('', views.index, name='list'),
    path('availability/', views.availability, name='availability'),
    path('new/', views.book, name='create'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/edit/', views.book, name='edit'),
    path('<int:pk>/cancel/', views.cancel, name='cancel'),
]
