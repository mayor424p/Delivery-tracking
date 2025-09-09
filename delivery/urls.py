from django.urls import path
from . import views

app_name = 'delivery'

urlpatterns = [
    path('', views.home, name='home'),
    path('track/<str:tracking_id>/', views.track_order, name='track_order'),
    path('api/update-location/', views.api_update_location, name='update_location'),
    path('api/location/<str:tracking_id>/latest/', views.api_latest_location, name='latest_location'),
    path('api/order/<str:tracking_id>/', views.api_order_detail, name='api_order_detail'),
    path('rider/', views.rider_dashboard, name='rider_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('api/admin/data/', views.admin_dashboard_data, name='admin_dashboard_data'),
    path('create-order/', views.create_order, name='create_order'),
    path('api/order/<str:tracking_id>/update-status/', views.api_update_status, name='api_update_status'),

]