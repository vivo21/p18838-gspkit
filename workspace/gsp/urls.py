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
    path("first-deals/", views.first_deals),
    path("first-deals/<int:pk>/approve/", views.first_deal_approve),
    path("first-deals/<int:pk>/reject/", views.first_deal_reject),
    path("first-deals/<int:pk>/resubmit/", views.first_deal_resubmit),
    path("expiry/scan/", views.expiry_scan),
    path("change-requests/", views.change_requests),
    path("change-requests/<int:pk>/approve/", views.change_request_approve),
    path("change-requests/<int:pk>/reject/", views.change_request_reject),
    path("archives/", views.archives),
    path("archives/restore/", views.archive_restore),
    path("purchase-orders/", views.purchase_orders),
    path("purchase-orders/<int:pk>/", views.purchase_order_detail),
    path("inbounds/", views.inbounds),
    path("alerts/", views.alerts),
    path("audits/", views.audits),
]
