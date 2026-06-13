from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.test import TestCase

from trips.services.hos_engine import (
    BREAK_TRIGGER,
    DutyStatus,
    DriverState,
    PlannedSegment,
    _append_segment,
    _apply_segment_to_state,
    plan_trip,
    split_segments_by_day,
)

TZ = ZoneInfo("America/Chicago")


class Deferred14HourWindowTests(TestCase):
    def test_off_before_drive_does_not_consume_14hr_window(self):
        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=TZ)
        state = DriverState(clock=start, last_rest_end=start)
        segments = []
        waypoints = []

        _append_segment(
            state, segments, waypoints,
            timedelta(hours=2), DutyStatus.OFF, "off_duty", "Pre-trip off",
        )
        self.assertFalse(state.window_active)
        self.assertEqual(state.window_since_on_duty, timedelta(0))

        _append_segment(
            state, segments, waypoints,
            timedelta(hours=1), DutyStatus.D, "drive", "Driving",
        )
        self.assertTrue(state.window_active)
        self.assertEqual(state.window_since_on_duty, timedelta(hours=1))


class ElapsedSinceRestTests(TestCase):
    def test_break_triggered_by_d_and_on_combined(self):
        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=TZ)
        state = DriverState(clock=start, last_rest_end=start)
        segments = []
        waypoints = []

        _append_segment(state, segments, waypoints, timedelta(hours=7), DutyStatus.D, "drive", "Drive")
        _append_segment(state, segments, waypoints, timedelta(hours=1), DutyStatus.ON, "pickup", "Pickup ON")

        self.assertGreaterEqual(state.elapsed_since_rest, BREAK_TRIGGER)


class PlanTripTests(TestCase):
    def test_500_mile_trip_has_break(self):
        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=TZ)
        result = plan_trip(
            trip_start_at=start,
            distance_to_pickup=250,
            distance_to_dropoff=250,
            current_cycle_used_hours=0,
            current_lat=41.88,
            current_lng=-87.63,
            pickup_lat=41.5,
            pickup_lng=-88.0,
            dropoff_lat=42.0,
            dropoff_lng=-87.0,
        )
        break_events = [s for s in result.segments if s.event_type == "break_30"]
        self.assertGreaterEqual(len(break_events), 1)

    def test_1200_mile_trip_has_fuel_and_rest(self):
        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=TZ)
        result = plan_trip(
            trip_start_at=start,
            distance_to_pickup=600,
            distance_to_dropoff=600,
            current_cycle_used_hours=0,
            current_lat=41.88,
            current_lng=-87.63,
            pickup_lat=40.0,
            pickup_lng=-90.0,
            dropoff_lat=42.0,
            dropoff_lng=-87.0,
        )
        fuel_events = [s for s in result.segments if s.event_type == "fuel"]
        rest_events = [s for s in result.segments if s.event_type == "rest_10"]
        self.assertGreaterEqual(len(fuel_events), 1)
        self.assertGreaterEqual(len(rest_events), 1)

    def test_high_cycle_usage_triggers_restart(self):
        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=TZ)
        result = plan_trip(
            trip_start_at=start,
            distance_to_pickup=300,
            distance_to_dropoff=300,
            current_cycle_used_hours=65,
            current_lat=41.88,
            current_lng=-87.63,
            pickup_lat=41.5,
            pickup_lng=-88.0,
            dropoff_lat=42.0,
            dropoff_lng=-87.0,
        )
        restart_events = [s for s in result.segments if s.event_type == "restart_34"]
        self.assertGreaterEqual(len(restart_events), 1)


class MidnightClippingTests(TestCase):
    def test_cross_midnight_segment_splits_at_235959_and_000000(self):
        tz = TZ
        start = datetime(2026, 6, 12, 22, 0, 0, tzinfo=tz)
        end = datetime(2026, 6, 13, 2, 0, 0, tzinfo=tz)
        seg = PlannedSegment(
            start=start, end=end, status=DutyStatus.D,
            event_type="drive", note="Cross midnight drive",
        )
        days = split_segments_by_day([seg], tz)
        self.assertEqual(len(days), 2)

        day1_end = days[0].segments[-1].end.astimezone(tz)
        self.assertEqual(day1_end.hour, 23)
        self.assertEqual(day1_end.minute, 59)
        self.assertEqual(day1_end.second, 59)

        day2_start = days[1].segments[0].start.astimezone(tz)
        self.assertEqual(day2_start.hour, 0)
        self.assertEqual(day2_start.minute, 0)
        self.assertEqual(day2_start.second, 0)
        self.assertEqual(day2_start.date().isoformat(), "2026-06-13")

    def test_clipped_durations_sum_to_original(self):
        tz = TZ
        start = datetime(2026, 6, 12, 22, 0, 0, tzinfo=tz)
        end = datetime(2026, 6, 13, 2, 0, 0, tzinfo=tz)
        original_duration = (end - start).total_seconds()
        seg = PlannedSegment(
            start=start, end=end, status=DutyStatus.D,
            event_type="drive", note="Cross midnight",
        )
        days = split_segments_by_day([seg], tz)
        clipped_total = sum(
            s.duration.total_seconds()
            for day in days
            for s in day.segments
        )
        self.assertAlmostEqual(clipped_total, original_duration, delta=1)

    def test_pre_trip_off_preserves_deferred_window_in_plan(self):
        start = datetime(2026, 6, 12, 6, 0, 0, tzinfo=TZ)
        result = plan_trip(
            trip_start_at=start,
            distance_to_pickup=100,
            distance_to_dropoff=100,
            current_cycle_used_hours=0,
            current_lat=41.88,
            current_lng=-87.63,
            pickup_lat=41.5,
            pickup_lng=-88.0,
            dropoff_lat=42.0,
            dropoff_lng=-87.0,
            pre_trip_off_hours=2,
        )
        off_segments = [s for s in result.segments if s.status == DutyStatus.OFF and s.start == start]
        self.assertEqual(len(off_segments), 1)
        first_drive = next(s for s in result.segments if s.status == DutyStatus.D)
        self.assertGreaterEqual(first_drive.start, start + timedelta(hours=2))
