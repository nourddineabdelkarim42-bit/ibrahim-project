from django.urls import path
from . import views

urlpatterns = [
    path('', views.Home, name='home'),
    path('book/', views.Book, name='book'),
    path('appointments/', views.Appointments, name='appointments'),
]