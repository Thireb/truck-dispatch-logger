import uuid

from django.db import models


class TripPlan(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    current_location = models.CharField(max_length=500)
    pickup_location = models.CharField(max_length=500)
    dropoff_location = models.CharField(max_length=500)
    current_cycle_used_hours = models.DecimalField(max_digits=5, decimal_places=1)
    trip_start_at = models.DateTimeField()
    total_distance_miles = models.FloatField(default=0)
    total_duration_hours = models.FloatField(default=0)
    violations = models.JSONField(default=list)
    route_polyline = models.JSONField(default=list)
    current_lat = models.FloatField(default=0)
    current_lng = models.FloatField(default=0)
    pickup_lat = models.FloatField(default=0)
    pickup_lng = models.FloatField(default=0)
    dropoff_lat = models.FloatField(default=0)
    dropoff_lng = models.FloatField(default=0)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Trip {self.id} ({self.current_location} → {self.dropoff_location})"


class TripDayLog(models.Model):
    trip = models.ForeignKey(TripPlan, on_delete=models.CASCADE, related_name="day_logs")
    date = models.DateField()
    segments = models.JSONField(default=list)
    totals = models.JSONField(default=dict)
    from_location = models.CharField(max_length=500, blank=True, default="")
    to_location = models.CharField(max_length=500, blank=True, default="")
    miles_driving = models.FloatField(default=0)

    class Meta:
        ordering = ["date"]
        unique_together = ["trip", "date"]

    def __str__(self) -> str:
        return f"{self.trip_id} — {self.date}"


class TripWaypoint(models.Model):
    trip = models.ForeignKey(TripPlan, on_delete=models.CASCADE, related_name="waypoints")
    lat = models.FloatField()
    lng = models.FloatField()
    type = models.CharField(max_length=50)
    occurred_at = models.DateTimeField()
    note = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["occurred_at"]

    def __str__(self) -> str:
        return f"{self.type} @ {self.occurred_at}"
