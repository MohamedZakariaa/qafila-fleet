from django.contrib import admin

from apps.fleet.models import Driver, Truck


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "company", "is_active")
    list_filter = ("company", "is_active")
    search_fields = ("name", "phone")


@admin.register(Truck)
class TruckAdmin(admin.ModelAdmin):
    list_display = ("code", "plate_number", "model_name", "driver", "current_odometer", "company")
    list_filter = ("company", "status")
    search_fields = ("code", "plate_number", "model_name")
