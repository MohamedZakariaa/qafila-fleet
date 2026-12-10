from django.contrib import admin

from apps.operations.models import Expense, FuelRecord, OdometerReading, RevenueEntry

admin.site.register(OdometerReading)
admin.site.register(FuelRecord)
admin.site.register(Expense)
admin.site.register(RevenueEntry)
