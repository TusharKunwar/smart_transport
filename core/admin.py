from django.contrib import admin
from .models import Driver, BusRoute, Bus, Seat, VehicleDocument, Stop, BusRouteStop
from django.contrib import admin

class VehicleDocumentInline(admin.TabularInline):
	model = VehicleDocument
	extra = 0
	readonly_fields = ('document', 'uploaded_at')

class DriverAdmin(admin.ModelAdmin):
	inlines = [VehicleDocumentInline]
	list_display = ('user', 'vehicle_number', 'seat_count', 'route', 'verified')
	list_filter = ('verified', 'route')

admin.site.register(Driver, DriverAdmin)
class BusRouteStopInline(admin.TabularInline):
	model = BusRouteStop
	extra = 1
	ordering = ('order',)
	autocomplete_fields = ['stop']

class BusRouteAdmin(admin.ModelAdmin):
	inlines = [BusRouteStopInline]
	list_display = ('name', 'is_active')
	search_fields = ('name',)

admin.site.register(BusRoute, BusRouteAdmin)
class StopAdmin(admin.ModelAdmin):
	search_fields = ['name']
	list_display = ('name', 'latitude', 'longitude')
	list_filter = ('name',)
	ordering = ('name',)
	fields = ('name', 'latitude', 'longitude')
	
	class Media:
		js = ('admin/js/stop_coordinates.js',)  # Optional: for coordinate validation

admin.site.register(Stop, StopAdmin)
admin.site.register(BusRouteStop)
admin.site.register(Bus)
admin.site.register(Seat)
