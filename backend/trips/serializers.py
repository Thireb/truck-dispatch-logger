from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import TripDayLog, TripPlan, TripWaypoint


class TripPlanRequestSerializer(serializers.Serializer):
    current_location = serializers.CharField(min_length=3, max_length=500)
    pickup_location = serializers.CharField(min_length=3, max_length=500)
    dropoff_location = serializers.CharField(min_length=3, max_length=500)
    current_cycle_used_hours = serializers.DecimalField(max_digits=5, decimal_places=1, min_value=0, max_value=70)
    trip_start_at = serializers.DateTimeField()
    save = serializers.BooleanField(default=False, required=False)
    pre_trip_off_hours = serializers.FloatField(default=0, min_value=0, required=False)

    def validate_trip_start_at(self, value):
        if value < timezone.now() - timedelta(days=7):
            pass
        return value


class TripSegmentSerializer(serializers.Serializer):
    start = serializers.CharField()
    end = serializers.CharField()
    status = serializers.CharField()
    event_type = serializers.CharField()
    note = serializers.CharField()
    lat = serializers.FloatField(allow_null=True, required=False)
    lng = serializers.FloatField(allow_null=True, required=False)


class TripDaySerializer(serializers.Serializer):
    date = serializers.CharField()
    segments = TripSegmentSerializer(many=True)
    totals = serializers.DictField(child=serializers.FloatField())
    from_location = serializers.CharField(allow_blank=True)
    to_location = serializers.CharField(allow_blank=True)
    miles_driving = serializers.FloatField()


class TripWaypointSerializer(serializers.Serializer):
    lat = serializers.FloatField()
    lng = serializers.FloatField()
    type = serializers.CharField()
    at = serializers.CharField()
    note = serializers.CharField()


class TripPlanResponseSerializer(serializers.Serializer):
    trip_id = serializers.UUIDField(allow_null=True)
    total_distance_miles = serializers.FloatField()
    total_duration_hours = serializers.FloatField()
    violations = serializers.ListField(child=serializers.CharField())
    route = serializers.DictField()
    waypoints = TripWaypointSerializer(many=True)
    days = TripDaySerializer(many=True)
    warnings = serializers.ListField(child=serializers.CharField(), required=False)


def persist_trip_plan(
    validated_data: dict,
    result,
    coords: dict,
    route_data: dict,
) -> TripPlan:
    trip = TripPlan.objects.create(
        current_location=validated_data["current_location"],
        pickup_location=validated_data["pickup_location"],
        dropoff_location=validated_data["dropoff_location"],
        current_cycle_used_hours=validated_data["current_cycle_used_hours"],
        trip_start_at=validated_data["trip_start_at"],
        total_distance_miles=result.total_distance_miles,
        total_duration_hours=result.total_duration_hours,
        violations=result.violations,
        route_polyline=route_data["polyline"],
        current_lat=coords["current"]["lat"],
        current_lng=coords["current"]["lng"],
        pickup_lat=coords["pickup"]["lat"],
        pickup_lng=coords["pickup"]["lng"],
        dropoff_lat=coords["dropoff"]["lat"],
        dropoff_lng=coords["dropoff"]["lng"],
    )
    for day in result.days:
        TripDayLog.objects.create(
            trip=trip,
            date=day.date,
            segments=[s.to_dict() for s in day.segments],
            totals=day.totals,
            from_location=day.from_location,
            to_location=day.to_location,
            miles_driving=day.miles_driving,
        )
    for wp in result.waypoints:
        TripWaypoint.objects.create(
            trip=trip,
            lat=wp.lat,
            lng=wp.lng,
            type=wp.type,
            occurred_at=wp.at,
            note=wp.note,
        )
    return trip


def build_response_dict(trip_id, result, route_data, warnings=None) -> dict:
    return {
        "trip_id": str(trip_id) if trip_id else None,
        "total_distance_miles": round(result.total_distance_miles, 1),
        "total_duration_hours": result.total_duration_hours,
        "violations": result.violations,
        "route": {"polyline": route_data["polyline"], "source": route_data.get("source", "unknown")},
        "waypoints": [wp.to_dict() for wp in result.waypoints],
        "days": [day.to_dict() for day in result.days],
        "warnings": warnings or [],
    }


def trip_plan_to_response(trip: TripPlan) -> dict:
    days = [
        {
            "date": log.date.isoformat(),
            "segments": log.segments,
            "totals": log.totals,
            "from_location": log.from_location,
            "to_location": log.to_location,
            "miles_driving": log.miles_driving,
        }
        for log in trip.day_logs.all()
    ]
    waypoints = [
        {
            "lat": wp.lat,
            "lng": wp.lng,
            "type": wp.type,
            "at": wp.occurred_at.isoformat(),
            "note": wp.note,
        }
        for wp in trip.waypoints.all()
    ]
    return {
        "trip_id": str(trip.id),
        "total_distance_miles": round(trip.total_distance_miles, 1),
        "total_duration_hours": trip.total_duration_hours,
        "violations": trip.violations,
        "route": {"polyline": trip.route_polyline, "source": "saved"},
        "waypoints": waypoints,
        "days": days,
        "warnings": [],
    }
