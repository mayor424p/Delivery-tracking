import requests
from django.shortcuts import render, get_object_or_404
from .models import Order, Location, Rider
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json

MAPBOX_TOKEN = "pk.eyJ1IjoiY29kZXJibGFjayIsImEiOiJjbWVxOWNocWUwc2dtMmpyMDcwNTdzMXo1In0.SKwXe86dnqFJMV0VHq_oxQ"

# ============================
# PAGES (Frontend Templates)
# ============================

def home(request):
    return render(request, 'delivery/home.html')

def rider_dashboard(request):
    """Rider dashboard where rider enters Tracking ID & sends GPS"""
    return render(request, 'delivery/rider_dashboard.html')

def track_order(request, tracking_id):
    """Receiver tracking page (public link with tracking ID)"""
    order = get_object_or_404(Order, tracking_id=tracking_id)
    return render(request, 'delivery/track.html', {'order': order})

def admin_dashboard(request):
    return render(request, 'delivery/admin_dashboard.html')

def geocode_address(address):
    url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{address}.json?limit=1&access_token={MAPBOX_TOKEN}"
    res = requests.get(url).json()
    if res["features"]:
        lng, lat = res["features"][0]["center"]
        return lat, lng
    return None, None

def create_order(request):
    """Form to create a new order"""
    riders = Rider.objects.filter(is_active=True).order_by('name')
    success = None
    error = None

    if request.method == "POST":
        try:
            sender_name = request.POST['sender_name']
            pickup_address = request.POST['pickup_address']
            receiver_name = request.POST['receiver_name']
            dropoff_address = request.POST['dropoff_address']
            contact_phone = request.POST['contact_phone']
            receiver_phone = request.POST['receiver_phone']
            item_description = request.POST.get('item_description', '')
            rider_id = request.POST.get('rider_id', '')

            pickup_lat = request.POST.get('pickup_lat')
            pickup_lng = request.POST.get('pickup_lng')
            dropoff_lat = request.POST.get('dropoff_lat')
            dropoff_lng = request.POST.get('dropoff_lng')

            pickup_lat = float(pickup_lat) if pickup_lat else None
            pickup_lng = float(pickup_lng) if pickup_lng else None 
            dropoff_lat = float(dropoff_lat) if dropoff_lat else None
            dropoff_lng = float(dropoff_lng) if dropoff_lng else None

            if pickup_lat is None or pickup_lng is None:
                pickup_lat, pickup_lng = geocode_address(pickup_address)
            if dropoff_lat is None or dropoff_lng is None:
                dropoff_lat, dropoff_lng = geocode_address(dropoff_address)

            assigned_rider = Rider.objects.get(rider_id=rider_id) if rider_id else None

            initial_status = Order.STATUS_AWAITING if assigned_rider else Order.STATUS_REGISTERED

            order = Order.objects.create(
               sender_name=sender_name,
                pickup_address=pickup_address,
                pickup_lat=pickup_lat,
                pickup_lng=pickup_lng,
                receiver_name=receiver_name,
                dropoff_address=dropoff_address,
                dropoff_lat=dropoff_lat,
                dropoff_lng=dropoff_lng,
                contact_phone=contact_phone,
                receiver_phone=receiver_phone,
                rider=assigned_rider,
                item_description=item_description,
                status=initial_status  
            )

            success = {
                'tracking_id': order.tracking_id,
                'tracking_link': request.build_absolute_uri(f'/track/{order.tracking_id}/')
            }
        except Exception as e:
            error = f"Error creating order: {str(e)}"
    
    return render(request, 'delivery/create_order.html', {
        'riders': riders,
        'success': success,
        'error': error
    })

# ============================
# API ENDPOINTS (AJAX/Frontend)
# ============================

def api_order_detail(request, tracking_id):
    """Return details of an order (for Rider Dashboard setup)"""
    try:
        order = Order.objects.get(tracking_id=tracking_id)
        return JsonResponse({
            'pickup_address': order.pickup_address,
            'pickup_lat': order.pickup_lat,
            'pickup_lng': order.pickup_lng,
            'dropoff_address': order.dropoff_address,
            'dropoff_lat': order.dropoff_lat,
            'dropoff_lng': order.dropoff_lng,
            'sender_name': order.sender_name,
            'sender_phone': order.contact_phone,
            'receiver_name': order.receiver_name,
            'receiver_phone': order.receiver_phone,
            'status': order.status,
            # Later you can add pickup/dropoff coords if geocoded
        })
    except Order.DoesNotExist:
        return JsonResponse({'error': 'Order not found'}, status=404)


@csrf_exempt
def api_update_location(request):
    """Rider sends GPS location updates"""
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            tracking_id = data.get('tracking_id')
            latitude = data.get('latitude')
            longitude = data.get('longitude')

            if not all([tracking_id, latitude, longitude]):
                return JsonResponse({'error': 'Missing required data'}, status=400)

            order = Order.objects.get(tracking_id=tracking_id)

            Location.objects.create(
                order=order,
                latitude=latitude,
                longitude=longitude
            )

            
            
            return JsonResponse({'status': 'success', 'message': 'Location saved'})
        except Order.DoesNotExist:
            return JsonResponse({'error': 'Order not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Only POST requests allowed'}, status=405)


def api_latest_location(request, tracking_id):
    """Return latest GPS location for an order (for Receiver dashboard)"""
    try:
        order = Order.objects.get(tracking_id=tracking_id)
        location = Location.objects.filter(order=order).order_by('-timestamp').first()
        if location:
            return JsonResponse({
                'latitude': location.latitude,
                'longitude': location.longitude,
                'status': order.status,
                'timestamp': timezone.localtime(location.timestamp).strftime("%H:%M")
            })
        else:
            return JsonResponse({'latitude': None, 'longitude': None, 'status': order.status})
    except Order.DoesNotExist:
        return JsonResponse({'error': 'Order not found'}, status=404)


def admin_dashboard_data(request):
    """Admin panel stats + latest orders"""
    total = Order.objects.count()
    in_transit = Order.objects.filter(status='In Transit').count()
    delivered = Order.objects.filter(status='Delivered').count()
    riders_online = Rider.objects.filter(is_active=True).count()

    orders = Order.objects.select_related('rider').order_by('-created_at')[:100]

    orders_data = []
    for order in orders:
        orders_data.append({
            'tracking_id': order.tracking_id,
            'receiver_name': order.receiver_name,
            'pickup_address': order.pickup_address,
            'dropoff_address': order.dropoff_address,
            'rider_name': order.rider.name if order.rider else None,
            'status': order.status,
            'created_at': timezone.localtime(order.created_at).strftime("%Y-%m-%d %H:%M")
        })

    return JsonResponse({
        'summary': {
            'total': total,
            'in_transit': in_transit,
            'delivered': delivered,
            'riders_online': riders_online
        },
        'orders': orders_data
    })

@csrf_exempt
def api_update_status(request, tracking_id):
    if request.method != "POST":
        return JsonResponse({'error': 'Only POST allowed'}, status=405)

    try:
        order = Order.objects.get(tracking_id=tracking_id)
        data = json.loads(request.body)
        new_status = data.get("status")

        valid = False

        # === Allowable transitions ===
        if new_status == Order.STATUS_TRANSIT and order.status in [Order.STATUS_AWAITING, Order.STATUS_REGISTERED]:
            order.status = Order.STATUS_TRANSIT
            valid = True

        elif new_status == Order.STATUS_DELIVERED and order.status == Order.STATUS_TRANSIT:
            order.status = Order.STATUS_DELIVERED
            valid = True

        elif new_status == Order.STATUS_CANCELLED and order.status in [Order.STATUS_AWAITING, Order.STATUS_REGISTERED]:
            order.status = Order.STATUS_CANCELLED
            valid = True

        if valid:
            order.save()
            return JsonResponse({'status': order.status})
        else:
            return JsonResponse({'error': 'Invalid transition'}, status=400)

    except Order.DoesNotExist:
        return JsonResponse({'error': 'Order not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
