from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient


class TripPlanAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("trips.views.route_legs")
    @patch("trips.views.geocode")
    def test_plan_trip_endpoint(self, mock_geocode, mock_route):
        mock_geocode.side_effect = lambda loc: {
            "lat": 41.88 if "Chicago" in loc else 39.77 if "Indianapolis" in loc else 42.33,
            "lng": -87.63 if "Chicago" in loc else -86.16 if "Indianapolis" in loc else -83.05,
            "display_name": loc,
        }
        mock_route.return_value = {
            "distance_to_pickup_miles": 185.0,
            "distance_to_dropoff_miles": 275.0,
            "total_distance_miles": 460.0,
            "polyline": [[41.88, -87.63], [39.77, -86.16], [42.33, -83.05]],
            "source": "test",
        }

        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=ZoneInfo("America/Chicago"))
        response = self.client.post(
            reverse("trip-plan"),
            {
                "current_location": "Chicago, IL",
                "pickup_location": "Indianapolis, IN",
                "dropoff_location": "Detroit, MI",
                "current_cycle_used_hours": "0",
                "trip_start_at": start.isoformat(),
                "save": False,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("days", data)
        self.assertGreater(len(data["days"]), 0)
        self.assertIn("route", data)
        self.assertIn("waypoints", data)

    @patch("trips.views.route_legs")
    @patch("trips.views.geocode")
    def test_save_and_retrieve_trip(self, mock_geocode, mock_route):
        mock_geocode.side_effect = lambda loc: {
            "lat": 41.88,
            "lng": -87.63,
            "display_name": loc,
        }
        mock_route.return_value = {
            "distance_to_pickup_miles": 100.0,
            "distance_to_dropoff_miles": 100.0,
            "total_distance_miles": 200.0,
            "polyline": [[41.88, -87.63], [42.0, -87.0]],
            "source": "test",
        }

        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=ZoneInfo("America/Chicago"))
        create = self.client.post(
            reverse("trip-plan"),
            {
                "current_location": "Chicago, IL",
                "pickup_location": "Milwaukee, WI",
                "dropoff_location": "Madison, WI",
                "current_cycle_used_hours": "10",
                "trip_start_at": start.isoformat(),
                "save": True,
            },
            format="json",
        )
        self.assertEqual(create.status_code, 200)
        trip_id = create.json()["trip_id"]
        self.assertIsNotNone(trip_id)

        detail = self.client.get(reverse("trip-detail", kwargs={"trip_id": trip_id}))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["trip_id"], trip_id)

    @patch("trips.views.route_legs")
    @patch("trips.views.geocode")
    def test_multi_day_trip_returns_200(self, mock_geocode, mock_route):
        mock_geocode.side_effect = lambda loc: {
            "lat": 41.88,
            "lng": -87.63,
            "display_name": loc,
        }
        mock_route.return_value = {
            "distance_to_pickup_miles": 600.0,
            "distance_to_dropoff_miles": 600.0,
            "total_distance_miles": 1200.0,
            "polyline": [[41.88, -87.63], [42.0, -87.0]],
            "source": "test",
        }

        start = datetime(2026, 6, 13, 6, 0, 0, tzinfo=ZoneInfo("America/Chicago"))
        response = self.client.post(
            reverse("trip-plan"),
            {
                "current_location": "Chicago, IL",
                "pickup_location": "Kansas City, MO",
                "dropoff_location": "Detroit, MI",
                "current_cycle_used_hours": "2",
                "trip_start_at": start.isoformat(),
                "pre_trip_off_hours": 4,
                "save": False,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertGreater(len(response.json()["days"]), 1)
