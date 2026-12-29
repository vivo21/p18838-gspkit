from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("suppliers/", views.suppliers),
    path("suppliers/<int:pk>/", views.supplier_detail),
    path("products/", views.products),
    path("products/<int:pk>/", views.product_detail),
    path("certificates/", views.certificates),
    path("certificates/<int:pk>/", views.certificate_detail),
]
