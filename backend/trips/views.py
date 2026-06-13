from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import TripPlan
from .serializers import (
    TripPlanRequestSerializer,
    TripPlanResponseSerializer,
    build_response_dict,
    persist_trip_plan,
    trip_plan_to_response,
)
from .services.geocoding import GeocodingError, geocode
from .services.hos_engine import plan_trip
from .services.routing import route_legs


class TripPlanView(APIView):
    def post(self, request):
        serializer = TripPlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        warnings = []

        try:
            coords = {
                "current": geocode(data["current_location"]),
                "pickup": geocode(data["pickup_location"]),
                "dropoff": geocode(data["dropoff_location"]),
            }
        except GeocodingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response(
                {"detail": f"Geocoding service error: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        current = (coords["current"]["lat"], coords["current"]["lng"])
        pickup = (coords["pickup"]["lat"], coords["pickup"]["lng"])
        dropoff = (coords["dropoff"]["lat"], coords["dropoff"]["lng"])

        route_data = route_legs(current, pickup, dropoff)
        if route_data.get("source") == "haversine":
            warnings.append("Routing API unavailable; using distance estimate.")

        tz_name = getattr(settings, "HOME_TERMINAL_TIMEZONE", "America/Chicago")

        result = plan_trip(
            trip_start_at=data["trip_start_at"],
            distance_to_pickup=route_data["distance_to_pickup_miles"],
            distance_to_dropoff=route_data["distance_to_dropoff_miles"],
            current_cycle_used_hours=float(data["current_cycle_used_hours"]),
            current_lat=current[0],
            current_lng=current[1],
            pickup_lat=pickup[0],
            pickup_lng=pickup[1],
            dropoff_lat=dropoff[0],
            dropoff_lng=dropoff[1],
            current_location=data["current_location"],
            pickup_location=data["pickup_location"],
            dropoff_location=data["dropoff_location"],
            pre_trip_off_hours=data.get("pre_trip_off_hours", 0),
            tz_name=tz_name,
        )

        trip_id = None
        if data.get("save"):
            trip = persist_trip_plan(data, result, coords, route_data)
            trip_id = trip.id

        response_data = build_response_dict(trip_id, result, route_data, warnings)
        return Response(response_data)


class TripDetailView(APIView):
    def get(self, request, trip_id):
        try:
            trip = TripPlan.objects.prefetch_related("day_logs", "waypoints").get(id=trip_id)
        except TripPlan.DoesNotExist:
            return Response({"detail": "Trip not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(trip_plan_to_response(trip))
