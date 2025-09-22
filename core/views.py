def driver_register(request):
    from .models import Driver, VehicleDocument, BusRoute
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        vehicle_number = request.POST.get('vehicle_number')
        seat_count = request.POST.get('seat_count')
        route_id = request.POST.get('route')
        files = request.FILES.getlist('vehicle_documents')
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('driver_register')
        user = User.objects.create_user(
            username=username, password=password, email=email)
        route = BusRoute.objects.filter(id=route_id).first() if route_id else None
        driver = Driver.objects.create(user=user, phone=phone, vehicle_number=vehicle_number, seat_count=seat_count or 25, route=route)
        for f in files:
            VehicleDocument.objects.create(driver=driver, document=f)
        messages.success(request, 'Driver registration successful. Awaiting admin verification.')
        return redirect('driver_login')
    routes = BusRoute.objects.all()
    return render(request, 'registration/driver_register.html', {'routes': routes})
from django.views.decorators.csrf import csrf_exempt
import json
import logging
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.db import models
from .models import BusRoute, Driver, Bus, Seat, Stop
from .models import Bookmark, PickupRequest, Message
from django.views.decorators.http import require_POST
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)


def homepage(request):
    # Collect stops from all bus routes
    stops = set()
    routes = BusRoute.objects.filter(is_active=True, drivers__buses__isnull=False).distinct()
    for route in routes:
        # Get stop names, not Stop objects
        stop_names = [stop.name for stop in route.get_stops_list()]
        stops.update(stop_names)
    stops = sorted(list(stops))
    
    # If no stops from routes, get all stops from database
    if not stops:
        stops = [stop.name for stop in Stop.objects.all().order_by('name')]

    buses_info = []
    pickup = request.GET.get('pickup', '').strip().lower() if 'pickup' in request.GET else ''
    destination = request.GET.get('destination', '').strip().lower() if 'destination' in request.GET else ''
    matching_routes = []
    if pickup and destination:
        for route in routes:
            stops_list = [stop.name.strip().lower() for stop in route.get_stops_list()]
            if pickup in stops_list and destination in stops_list:
                matching_routes.append(route)

        import math
        def haversine(lat1, lon1, lat2, lon2):
            R = 6371  # Earth radius in km
            phi1 = math.radians(lat1)
            phi2 = math.radians(lat2)
            dphi = math.radians(lat2 - lat1)
            dlambda = math.radians(lon2 - lon1)
            a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            return R * c

        def get_stop_coords(stop_name):
            # Try to find the stop in the database first
            try:
                stop = Stop.objects.get(name__iexact=stop_name)
                return (stop.latitude, stop.longitude)
            except Stop.DoesNotExist:
                # Fallback to hardcoded coordinates for common places
                stop_coords = {
                    'kathmandu': (27.7172, 85.3240),
                    'lalitpur': (27.6644, 85.3188),
                    'bhaktapur': (27.6710, 85.4298),
                }
                return stop_coords.get(stop_name.lower())

        for route in matching_routes:
            # Get the first bus from drivers on this route
            bus = Bus.objects.filter(driver__route=route).first()
            available_seats = bus.seats.filter(is_available=True).count() if bus else 0
            eta = None
            bus_lat = getattr(bus, 'current_lat', None)
            bus_lng = getattr(bus, 'current_lng', None)
            has_live_location = bus and bus_lat is not None and bus_lng is not None
            if has_live_location:
                pickup_coords = get_stop_coords(pickup)
                if pickup_coords:
                    distance_km = haversine(bus_lat, bus_lng, pickup_coords[0], pickup_coords[1])
                    avg_speed_kmh = 25
                    eta = int((distance_km / avg_speed_kmh) * 60)
                    if eta < 1:
                        eta = 1
                else:
                    import random
                    eta = random.randint(2, 15)
            else:
                import random
                eta = random.randint(2, 15)
            buses_info.append({
                'route': route,
                'bus': bus,
                'eta': eta,
                'available_seats': available_seats,
            })
    context = {
        'stops': stops,
        'buses_info': buses_info,
        'pickup': pickup,
        'destination': destination,
    }
    return render(request, 'user/homepage.html', context)


def driver_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(username=username, password=password)
        if user:
            if hasattr(user, 'driver_profile'):
                login(request, user)
                return redirect('driver_dashboard')
            else:
                messages.error(request, 'Not registered as a driver.')
                return redirect('driver_login')
        messages.error(request, 'Invalid credentials.')
        return redirect('driver_login')
    return render(request, 'registration/driver_login.html')


@login_required
def driver_dashboard(request):
    if not hasattr(request.user, 'driver_profile'):
        return redirect('homepage')
    driver = request.user.driver_profile
    route = driver.route
    bus = None
    seats = []
    last_row_start = None
    seat_grid_columns = []
    if route:
        # Get the bus for this driver
        bus = Bus.objects.filter(driver=driver).first()
        if request.method == 'POST' and not bus:
            # Create bus and seats
            total_seats = int(request.POST.get('total_seats', 25))
            number_plate = request.POST.get('number_plate')
            bus = Bus.objects.create(number_plate=number_plate, total_seats=total_seats, driver=driver)
            bus.create_seats()
        if bus:
            bus.create_seats()
            seats = list(bus.seats.order_by('seat_number').all())
            # Realistic seat arrangement logic
            seat_grid_columns = []
            # Example: 4 rows, door at col 2, last row 5 seats (2 left, 1 middle, 2 right)
            # For demo: 4 rows of 4, then last row of 5
            rows = []
            n = len(seats)
            if n >= 9:
                # 3 rows of 4 (left: 2, aisle, right: 2), then last row of 5
                for r in range(3):
                    row = []
                    for c in range(4):
                        idx = r*4 + c
                        if idx < n-5:
                            row.append(seats[idx])
                    rows.append(row)
                # Last row
                last_row = []
                for i in range(n-5, n):
                    last_row.append(seats[i])
                rows.append(last_row)
            else:
                # fallback: single row
                rows = [seats]
            # Flatten for template: (seat, row_idx, col_idx)
            seat_grid_columns = []
            for row_idx, row in enumerate(rows):
                for col_idx, seat in enumerate(row):
                    seat_grid_columns.append((seat, row_idx, col_idx))
            last_row_start = n-5 if n >= 9 else 0
    context = {
        'driver': driver,
        'route': route,
        'bus': bus,
        'seats': seats,
        'last_row_start': last_row_start,
        'seat_grid_columns': seat_grid_columns,
    }
    context['seat_rows'] = rows if route and bus else []
    return render(request, 'driver/dashboard.html', context)


@csrf_exempt
@login_required
def toggle_seat(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            seat_id = data.get('seat_id')
            seat = Seat.objects.get(id=seat_id)
            seat.is_available = not seat.is_available
            seat.save()
            return JsonResponse({'status': 'success', 'is_available': seat.is_available})
        except Exception as e:
            return JsonResponse({'status': 'error', 'error': str(e)})
    return JsonResponse({'status': 'error', 'error': 'Invalid request'})


def update_location(request):
    # This view is used via AJAX to update driver's location.
    if request.method == 'POST' and request.user.is_authenticated and hasattr(request.user, 'driver_profile'):
        lat = request.POST.get('lat')
        lng = request.POST.get('lng')
        driver = request.user.driver_profile
        driver.current_lat = lat
        driver.current_lng = lng
        driver.save()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'})


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(username=username, password=password)
        if user:
            login(request, user)
            return redirect('homepage')
        messages.error(request, 'Invalid credentials.')
        return redirect('user_login')
    return render(request, 'registration/user_login.html')


def user_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('user_register')
        User.objects.create_user(
            username=username, password=password, email=email)
        messages.success(request, 'Registration successful.')
        return redirect('user_login')
    return render(request, 'registration/user_register.html')


def track_bus(request, bus_id):
    # Display live tracking and seat info for the selected bus.
    from .models import Bus
    bus = Bus.objects.filter(id=bus_id).first()
    seats = list(bus.seats.order_by('seat_number').all()) if bus else []
    # Realistic seat arrangement logic (same as above)
    seat_grid_columns = []
    rows = []
    n = len(seats)
    if n >= 9:
        for r in range(3):
            row = []
            for c in range(4):
                idx = r*4 + c
                if idx < n-5:
                    row.append(seats[idx])
            rows.append(row)
        last_row = []
        for i in range(n-5, n):
            last_row.append(seats[i])
        rows.append(last_row)
    else:
        rows = [seats]
    for row_idx, row in enumerate(rows):
        for col_idx, seat in enumerate(row):
            seat_grid_columns.append((seat, row_idx, col_idx))
    last_row_start = n-5 if n >= 9 else 0
    # Determine if the current user has bookmarked this bus
    is_bookmarked = False
    if request.user.is_authenticated:
        is_bookmarked = Bookmark.objects.filter(user=request.user, bus=bus).exists()

    # Chat room naming: user_<uid>_driver_<did>
    chat_room = None
    if request.user.is_authenticated and bus and bus.driver and bus.driver.user:
        chat_room = f'user_{request.user.id}_driver_{bus.driver.user.id}'

    # allow prefilling pickup stop via query param (e.g., ?pickup=Kathmandu)
    default_pickup = request.GET.get('pickup', '')

    return render(request, 'user/tracking.html', {
        'bus_id': bus_id,
        'bus': bus,
        'seats': seats,
        'last_row_start': last_row_start,
        'seat_grid_columns': seat_grid_columns,
        'seat_rows': rows,
        'is_bookmarked': is_bookmarked,
        'chat_room': chat_room,
        'default_pickup': default_pickup,
    })


@login_required
@require_POST
def bookmark_bus(request):
    try:
        bus_id = int(request.POST.get('bus_id'))
        bus = Bus.objects.get(id=bus_id)
        Bookmark.objects.get_or_create(user=request.user, bus=bus)
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)})


@login_required
@require_POST
def remove_bookmark(request):
    try:
        bus_id = int(request.POST.get('bus_id'))
        Bookmark.objects.filter(user=request.user, bus_id=bus_id).delete()
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)})


@login_required
@require_POST
def send_pickup_request(request):
    try:
        bus_id = int(request.POST.get('bus_id'))
        stop = request.POST.get('stop')
        message = request.POST.get('message', '')
        bus = Bus.objects.get(id=bus_id)
        pickup = PickupRequest.objects.create(user=request.user, bus=bus, stop=stop, message=message)
        # Log the notification payload for auditing
        try:
            logger.info('PickupRequest created: id=%s user_id=%s bus_id=%s stop=%s', pickup.id, request.user.id, bus.id, extra={'stop': stop})
        except Exception:
            logger.exception('Failed to log pickup creation')
        # Notify driver via channels group
        try:
            channel_layer = get_channel_layer()
            if bus.driver and bus.driver.user:
                driver_group = f'driver_{bus.driver.user.id}'
                payload = {
                    'type': 'pickup_notification',
                    'pickup_id': pickup.id,
                    'user_id': request.user.id,
                    'user_username': getattr(request.user, 'username', None),
                    'bus_id': bus.id,
                    'stop': pickup.stop,
                    'message': pickup.message,
                }
                logger.info('Sending pickup_notification to %s payload=%s', driver_group, payload)
                async_to_sync(channel_layer.group_send)(driver_group, payload)
        except Exception:
            pass
        return JsonResponse({'status': 'success', 'pickup_id': pickup.id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)})


@login_required
def driver_notifications(request):
    # For drivers to see pickup requests targeting their buses
    if not hasattr(request.user, 'driver_profile'):
        return JsonResponse({'status': 'error', 'error': 'Not a driver'})
    driver = request.user.driver_profile
    pickups = PickupRequest.objects.filter(bus__driver=driver).order_by('-created_at')[:50]
    unread_count = PickupRequest.objects.filter(bus__driver=driver, seen_by_driver=False).count()
    data = [
        {
            'id': p.id,
            'user_id': p.user.id,
            'user': p.user.username,
            'stop': p.stop,
            'message': p.message,
            'status': p.status,
            'created_at': p.created_at.isoformat(),
            'seen': p.seen_by_driver,
        }
        for p in pickups
    ]
    return JsonResponse({'status': 'success', 'pickups': data, 'unread_count': unread_count, 'recent': data[:10]})


def user_profile(request, user_id):
    try:
        profile_user = User.objects.get(id=user_id)
        # pickup history for this user
        pickups = PickupRequest.objects.filter(user=profile_user).order_by('-created_at')[:200]
        # bookmarks for this user
        bookmarks = Bookmark.objects.filter(user=profile_user).select_related('bus').order_by('-created_at')[:200]

        # derive a simple "tracked_buses" list from pickups and bookmarks (unique, recent first)
        tracked = []
        seen = set()
        for p in pickups:
            if p.bus and p.bus.id not in seen:
                tracked.append(p.bus)
                seen.add(p.bus.id)
        for b in bookmarks:
            if b.bus and b.bus.id not in seen:
                tracked.append(b.bus)
                seen.add(b.bus.id)

        context = {
            'profile_user': profile_user,
            'pickups': pickups,
            'bookmarks': bookmarks,
            'tracked_buses': tracked,
        }
        return render(request, 'user/profile.html', context)
    except User.DoesNotExist:
        return render(request, 'user/profile.html', {'profile_user': None})


def logout_view(request):
    """Simple logout view that accepts GET and redirects to homepage."""
    try:
        logout(request)
    except Exception:
        pass
    return redirect('homepage')


def stops_list(request):
    """Display all bus stops with their coordinates for reference."""
    stops = Stop.objects.all().order_by('name')
    context = {
        'stops': stops,
    }
    return render(request, 'user/stops_list.html', context)


@login_required
@require_POST
def mark_pickup_seen(request):
    try:
        pickup_id = int(request.POST.get('pickup_id'))
        p = PickupRequest.objects.filter(id=pickup_id).first()
        if not p:
            return JsonResponse({'status': 'error', 'error': 'not found'})
        # ensure driver owns the bus
        if not hasattr(request.user, 'driver_profile') or p.bus.driver != request.user.driver_profile:
            return JsonResponse({'status': 'error', 'error': 'unauthorized'})
        p.seen_by_driver = True
        p.save(update_fields=['seen_by_driver'])
        return JsonResponse({'status': 'ok'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)})


@login_required
@require_POST
def clear_all_pickups(request):
    try:
        if not hasattr(request.user, 'driver_profile'):
            return JsonResponse({'status': 'error', 'error': 'Not a driver'})
        driver = request.user.driver_profile
        # mark all pickups for this driver's buses as seen
        qs = PickupRequest.objects.filter(bus__driver=driver, seen_by_driver=False)
        count = qs.update(seen_by_driver=True)
        return JsonResponse({'status': 'ok', 'cleared': count})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)})


@login_required
def fetch_messages(request, other_user_id):
    # Fetch recent messages between request.user and other_user_id
    try:
        other = User.objects.get(id=other_user_id)
        msgs = Message.objects.filter(
            (models.Q(sender=request.user) & models.Q(recipient=other)) |
            (models.Q(sender=other) & models.Q(recipient=request.user))
        ).order_by('created_at')[:200]
        data = [
            {'id': m.id, 'sender': m.sender.username, 'recipient': m.recipient.username, 'content': m.content, 'created_at': m.created_at.isoformat(), 'read': m.read}
            for m in msgs
        ]
        return JsonResponse({'status': 'success', 'messages': data})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)})
