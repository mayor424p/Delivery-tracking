from django.db import models
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
# from .models import Order
import json
import random
import string
import uuid

def generate_tracking_id():
    return 'TRK' + ''.join(random.choices(string.digits, k=9))

class Rider(models.Model):
    rider_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=50)
    phone = models.CharField(max_length=15)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.rider_id})"
    

class Order(models.Model):
    STATUS_REGISTERED = 'Registered'
    STATUS_AWAITING = 'Awaiting Pickup'
    STATUS_TRANSIT = 'In Transit'
    STATUS_DELIVERED = 'Delivered'
    STATUS_CANCELLED = 'Cancelled'

    STATUS_CHOICES = [
        (STATUS_REGISTERED, 'Registered'),
        (STATUS_AWAITING, 'Awaiting Pickup'),
        (STATUS_TRANSIT, 'In Transit'),
        (STATUS_DELIVERED, 'Delivered'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]
    tracking_id = models.CharField(max_length=12, unique=True, default=generate_tracking_id)
    sender_name = models.CharField(max_length=50)
    pickup_address = models.TextField()
    pickup_lat = models.FloatField(null=True, blank=True)
    pickup_lng = models.FloatField(null=True, blank=True)
    receiver_name = models.CharField(max_length=50)
    dropoff_address = models.TextField()
    dropoff_lat = models.FloatField(null=True, blank=True)
    dropoff_lng = models.FloatField(null=True, blank=True)
    contact_phone = models.CharField(max_length=15)
    rider = models.ForeignKey(Rider, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Registered')
    created_at = models.DateTimeField(auto_now_add=True)
    receiver_phone = models.CharField(max_length=15, blank=True, null=True)
    item_description = models.TextField(blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.tracking_id:
            self.tracking_id = "TRK" + str(uuid.uuid4().int)[:10]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.tracking_id} - {self.receiver_name}"
    
    @property
    def can_start(self):
        return self.status in (self.STATUS_REGISTERED, self.STATUS_AWAITING) and self.rider is not None 
    
    @property
    def can_complete(self):
        return self.status == self.STATUS_TRANSIT

    @property
    def can_cancel(self):
        return self.status in (self.STATUS_REGISTERED, self.STATUS_AWAITING)
    
    
class Location(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    latitude = models.FloatField()
    longitude = models.FloatField()
    timestamp = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.order.tracking_id} @ {self.latitude}, {self.longitude}"
    

class RiderLocation(models.Model):
    rider = models.ForeignKey(Rider, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    latitude = models.FloatField()
    longitude = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)



@csrf_exempt
def api_update_status(request, tracking_id):
    if request.method != "POST":
        return JsonResponse({'error': 'Only POST allowed'}, status=405)

    try:
        order = Order.objects.get(tracking_id=tracking_id)
        data = json.loads(request.body)
        new_status = data.get("status")

        valid = False
        if new_status == Order.STATUS_TRANSIT and order.can_start:
            order.status = Order.STATUS_TRANSIT
            valid = True
        elif new_status == Order.STATUS_DELIVERED and order.can_complete:
            order.status = Order.STATUS_DELIVERED
            valid = True
        elif new_status == Order.STATUS_CANCELLED and order.can_cancel:
            order.status = Order.STATUS_CANCELLED
            valid = True

        if valid:
            order.save()
            return JsonResponse({'status': order.status})
        else:
            return JsonResponse({'error': 'Invalid transition'}, status=400)

    except Order.DoesNotExist:
        return JsonResponse({'error': 'Order not found'}, status=404)


# Create your models here.
