from django.contrib import admin
from .models import Rider, Order, Location

@admin.register(Rider)
class RiderAdmin(admin.ModelAdmin):
    list_display = ('rider_id', 'name', 'phone', 'is_active')
    list_filter = ('is_active', 'date_joined')
    search_fields = ( 'traking_id','reciver_name', 'contact_phone')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('tracking_id', 'sender_name', 'receiver_name',  'rider', 'status')
    list_filter = ('status', 'rider', 'created_at')
    search_fields = ('tracking_id',  'reciver_name', 'contact_phone')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "rider":
            kwargs["queryset"] = Rider.objects.filter(is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('order', 'latitude', 'longitude', 'timestamp')
    search_fields = ('order__tracking_id',)
    

# Register your models here.
