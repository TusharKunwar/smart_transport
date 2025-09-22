from django.core.management.base import BaseCommand
from core.models import Stop, BusRoute, BusRouteStop


class Command(BaseCommand):
    help = 'Populate the database with sample bus stops for Kathmandu area'

    def handle(self, *args, **options):
        # Sample bus stops for Kathmandu area with precise coordinates
        stops_data = [
            # Major areas in Kathmandu
            {'name': 'Kathmandu', 'lat': 27.7172, 'lng': 85.3240},
            {'name': 'Thamel', 'lat': 27.7167, 'lng': 85.3125},
            {'name': 'Durbar Square', 'lat': 27.7045, 'lng': 85.3073},
            {'name': 'Swayambhunath', 'lat': 27.7149, 'lng': 85.2906},
            {'name': 'Boudhanath', 'lat': 27.7218, 'lng': 85.3608},
            {'name': 'Pashupatinath', 'lat': 27.7109, 'lng': 85.3484},
            {'name': 'New Road', 'lat': 27.7069, 'lng': 85.3125},
            {'name': 'Ratna Park', 'lat': 27.7089, 'lng': 85.3156},
            {'name': 'Tundikhel', 'lat': 27.7089, 'lng': 85.3189},
            {'name': 'Kalimati', 'lat': 27.7045, 'lng': 85.3045},
            {'name': 'Kalanki', 'lat': 27.7045, 'lng': 85.2906},
            {'name': 'Kalimati Chowk', 'lat': 27.7045, 'lng': 85.3045},
            {'name': 'Balkumari', 'lat': 27.7045, 'lng': 85.3189},
            {'name': 'Koteshwor', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Baneshwor', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Gongabu', 'lat': 27.7333, 'lng': 85.3333},
            {'name': 'Balaju', 'lat': 27.7333, 'lng': 85.3189},
            {'name': 'Sankhamul', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Chabahil', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Bauddha', 'lat': 27.7218, 'lng': 85.3608},
            
            # Lalitpur area
            {'name': 'Lalitpur', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Patan Durbar Square', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Jawalakhel', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Lagankhel', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Pulchowk', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Kupondole', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Sanepa', 'lat': 27.6644, 'lng': 85.3188},
            {'name': 'Satdobato', 'lat': 27.6644, 'lng': 85.3188},
            
            # Bhaktapur area
            {'name': 'Bhaktapur', 'lat': 27.6710, 'lng': 85.4298},
            {'name': 'Bhaktapur Durbar Square', 'lat': 27.6710, 'lng': 85.4298},
            {'name': 'Suryabinayak', 'lat': 27.6710, 'lng': 85.4298},
            {'name': 'Thimi', 'lat': 27.6710, 'lng': 85.4298},
            {'name': 'Madhyapur Thimi', 'lat': 27.6710, 'lng': 85.4298},
            
            # Airport and major transport hubs
            {'name': 'Tribhuvan Airport', 'lat': 27.6966, 'lng': 85.3591},
            {'name': 'Gongabu Bus Park', 'lat': 27.7333, 'lng': 85.3333},
            {'name': 'New Bus Park', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Old Bus Park', 'lat': 27.7045, 'lng': 85.3333},
            
            # Ring Road areas
            {'name': 'Ring Road', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Kalimati Ring Road', 'lat': 27.7045, 'lng': 85.3045},
            {'name': 'Kalanki Ring Road', 'lat': 27.7045, 'lng': 85.2906},
            {'name': 'Koteshwor Ring Road', 'lat': 27.7045, 'lng': 85.3333},
            {'name': 'Baneshwor Ring Road', 'lat': 27.7045, 'lng': 85.3333},
        ]
        
        created_count = 0
        for stop_data in stops_data:
            stop, created = Stop.objects.get_or_create(
                name=stop_data['name'],
                defaults={
                    'latitude': stop_data['lat'],
                    'longitude': stop_data['lng']
                }
            )
            if created:
                created_count += 1
                self.stdout.write(f'Created stop: {stop.name} ({stop.latitude}, {stop.longitude})')
            else:
                self.stdout.write(f'Stop already exists: {stop.name}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} new stops. Total stops: {Stop.objects.count()}')
        )
        
        # Create some sample routes
        self.create_sample_routes()
    
    def create_sample_routes(self):
        """Create some sample bus routes with stops"""
        routes_data = [
            {
                'name': 'Kathmandu - Lalitpur Route',
                'stops': ['Kathmandu', 'Thamel', 'Durbar Square', 'New Road', 'Ratna Park', 'Pulchowk', 'Lalitpur']
            },
            {
                'name': 'Ring Road Circular',
                'stops': ['Kalimati', 'Kalanki', 'Koteshwor', 'Baneshwor', 'Gongabu', 'Balaju']
            },
            {
                'name': 'Airport - Thamel Route',
                'stops': ['Tribhuvan Airport', 'Bauddha', 'Chabahil', 'Baneshwor', 'Thamel', 'Kathmandu']
            },
            {
                'name': 'Kathmandu - Bhaktapur Route',
                'stops': ['Kathmandu', 'Baneshwor', 'Koteshwor', 'Balkumari', 'Suryabinayak', 'Bhaktapur']
            }
        ]
        
        for route_data in routes_data:
            route, created = BusRoute.objects.get_or_create(
                name=route_data['name'],
                defaults={'is_active': True}
            )
            
            if created:
                self.stdout.write(f'Created route: {route.name}')
                # Add stops to route
                for order, stop_name in enumerate(route_data['stops']):
                    try:
                        stop = Stop.objects.get(name=stop_name)
                        bus_route_stop, created = BusRouteStop.objects.get_or_create(
                            busroute=route,
                            stop=stop,
                            defaults={'order': order}
                        )
                        if created:
                            self.stdout.write(f'  Added stop {order+1}: {stop.name}')
                        else:
                            self.stdout.write(f'  Stop {stop.name} already in route')
                    except Stop.DoesNotExist:
                        self.stdout.write(f'  Warning: Stop "{stop_name}" not found')
            else:
                self.stdout.write(f'Route already exists: {route.name}')
