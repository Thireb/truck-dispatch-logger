from django.contrib import admin

from .models import TripDayLog, TripPlan, TripWaypoint

admin.site.register(TripPlan)
admin.site.register(TripDayLog)
admin.site.register(TripWaypoint)
