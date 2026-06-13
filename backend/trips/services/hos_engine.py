"""Pure-Python FMCSA HOS trip planning engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, time
from enum import Enum
from typing import Any
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)
MIN_30 = timedelta(minutes=30)
AVG_SPEED_MPH = 60.0
CYCLE_LIMIT = timedelta(hours=70)
DRIVE_LIMIT = timedelta(hours=11)
WINDOW_LIMIT = timedelta(hours=14)
BREAK_TRIGGER = timedelta(hours=8)
REST_10 = timedelta(hours=10)
REST_34 = timedelta(hours=34)
PICKUP_ON = timedelta(hours=1)
DROPOFF_ON = timedelta(hours=1)
FUEL_INTERVAL_MILES = 1000.0
FUEL_DURATION = MIN_30


class DutyStatus(str, Enum):
    OFF = "OFF"
    SB = "SB"
    D = "D"
    ON = "ON"


@dataclass
class PlannedSegment:
    start: datetime
    end: datetime
    status: DutyStatus
    event_type: str
    note: str
    lat: float | None = None
    lng: float | None = None

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "status": self.status.value,
            "event_type": self.event_type,
            "note": self.note,
            "lat": self.lat,
            "lng": self.lng,
        }


@dataclass
class DriverState:
    clock: datetime
    drive_since_reset: timedelta = timedelta(0)
    window_since_on_duty: timedelta = timedelta(0)
    window_active: bool = False
    elapsed_since_rest: timedelta = timedelta(0)
    last_rest_end: datetime | None = None
    cycle_used: timedelta = timedelta(0)
    miles_since_fuel: float = 0.0
    current_status: DutyStatus | None = None


@dataclass
class RouteLeg:
    name: str
    distance_miles: float
    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float


@dataclass
class TripWaypoint:
    lat: float
    lng: float
    type: str
    at: datetime
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "lat": self.lat,
            "lng": self.lng,
            "type": self.type,
            "at": self.at.isoformat(),
            "note": self.note,
        }


@dataclass
class TripDay:
    date: str
    segments: list[PlannedSegment]
    totals: dict[str, float]
    from_location: str
    to_location: str
    miles_driving: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "date": self.date,
            "segments": [s.to_dict() for s in self.segments],
            "totals": self.totals,
            "from_location": self.from_location,
            "to_location": self.to_location,
            "miles_driving": self.miles_driving,
        }


@dataclass
class TripPlanResult:
    segments: list[PlannedSegment] = field(default_factory=list)
    waypoints: list[TripWaypoint] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    days: list[TripDay] = field(default_factory=list)
    total_distance_miles: float = 0.0
    total_duration_hours: float = 0.0


def _interpolate(
    start_lat: float,
    start_lng: float,
    end_lat: float,
    end_lng: float,
    fraction: float,
) -> tuple[float, float]:
    f = max(0.0, min(1.0, fraction))
    return (
        start_lat + (end_lat - start_lat) * f,
        start_lng + (end_lng - start_lng) * f,
    )


def _apply_segment_to_state(state: DriverState, segment: PlannedSegment) -> None:
    duration = segment.duration
    status = segment.status

    if status in (DutyStatus.D, DutyStatus.ON):
        if not state.window_active:
            state.window_active = True
            state.window_since_on_duty = timedelta(0)
        state.window_since_on_duty += duration
        state.elapsed_since_rest += duration
        if status == DutyStatus.D:
            state.drive_since_reset += duration
        state.cycle_used += duration
    elif status in (DutyStatus.OFF, DutyStatus.SB):
        if duration >= MIN_30:
            state.elapsed_since_rest = timedelta(0)
            state.last_rest_end = segment.end
        if duration >= REST_10:
            state.drive_since_reset = timedelta(0)
            state.window_active = False
            state.window_since_on_duty = timedelta(0)
        if duration >= REST_34:
            state.cycle_used = timedelta(0)

    state.clock = segment.end
    state.current_status = status


def _append_segment(
    state: DriverState,
    segments: list[PlannedSegment],
    waypoints: list[TripWaypoint],
    duration: timedelta,
    status: DutyStatus,
    event_type: str,
    note: str,
    lat: float | None = None,
    lng: float | None = None,
    add_waypoint: bool = False,
) -> PlannedSegment:
    start = state.clock
    end = start + duration
    segment = PlannedSegment(
        start=start,
        end=end,
        status=status,
        event_type=event_type,
        note=note,
        lat=lat,
        lng=lng,
    )
    segments.append(segment)
    _apply_segment_to_state(state, segment)
    if add_waypoint:
        waypoints.append(
            TripWaypoint(
                lat=lat or 0.0,
                lng=lng or 0.0,
                type=event_type,
                at=start,
                note=note,
            )
        )
    return segment


def _max_drivable_duration(state: DriverState, miles_remaining: float) -> timedelta:
    drive_by_miles = timedelta(hours=miles_remaining / AVG_SPEED_MPH)
    drive_by_11 = DRIVE_LIMIT - state.drive_since_reset
    drive_by_break = BREAK_TRIGGER - state.elapsed_since_rest
    limits = [drive_by_miles, drive_by_11, drive_by_break]
    if state.window_active:
        limits.append(WINDOW_LIMIT - state.window_since_on_duty)
    cycle_remaining = CYCLE_LIMIT - state.cycle_used
    if cycle_remaining <= timedelta(0):
        return timedelta(0)
    limits.append(cycle_remaining)
    result = min(limits)
    return max(timedelta(0), result)


def _needs_cycle_restart(state: DriverState) -> bool:
    return state.cycle_used >= CYCLE_LIMIT


def _needs_break(state: DriverState) -> bool:
    return state.elapsed_since_rest >= BREAK_TRIGGER


def _needs_10hr_rest(state: DriverState) -> bool:
    if state.drive_since_reset >= DRIVE_LIMIT:
        return True
    if state.window_active and state.window_since_on_duty >= WINDOW_LIMIT:
        return True
    return False


def _drive_leg(
    state: DriverState,
    segments: list[PlannedSegment],
    waypoints: list[TripWaypoint],
    violations: list[str],
    leg: RouteLeg,
    miles_remaining_on_leg: list[float],
    total_miles_before_leg: float,
) -> None:
    """Drive one leg, handling HOS stops and mandatory events."""
    miles_left = miles_remaining_on_leg[0]
    miles_driven_on_leg = leg.distance_miles - miles_left
    total_miles = total_miles_before_leg + miles_driven_on_leg

    while miles_left > 0.001:
        if _needs_cycle_restart(state):
            _append_segment(
                state,
                segments,
                waypoints,
                REST_34,
                DutyStatus.OFF,
                "restart_34",
                "34-hour cycle restart",
                leg.end_lat,
                leg.end_lng,
                add_waypoint=True,
            )
            continue

        if _needs_break(state):
            _append_segment(
                state,
                segments,
                waypoints,
                MIN_30,
                DutyStatus.OFF,
                "break_30",
                "30-minute break (8-hour rule)",
                *_interpolate(
                    leg.start_lat,
                    leg.start_lng,
                    leg.end_lat,
                    leg.end_lng,
                    miles_driven_on_leg / leg.distance_miles if leg.distance_miles else 0,
                ),
                add_waypoint=True,
            )
            continue

        if _needs_10hr_rest(state):
            lat, lng = _interpolate(
                leg.start_lat,
                leg.start_lng,
                leg.end_lat,
                leg.end_lng,
                miles_driven_on_leg / leg.distance_miles if leg.distance_miles else 0,
            )
            _append_segment(
                state,
                segments,
                waypoints,
                REST_10,
                DutyStatus.SB,
                "rest_10",
                "10-hour sleeper berth rest",
                lat,
                lng,
                add_waypoint=True,
            )
            continue

        max_drive = _max_drivable_duration(state, miles_left)
        if max_drive <= timedelta(0):
            if state.drive_since_reset >= DRIVE_LIMIT:
                violations.append("would_violate_11hr")
            if state.window_active and state.window_since_on_duty >= WINDOW_LIMIT:
                violations.append("would_violate_14hr")
            if state.cycle_used >= CYCLE_LIMIT:
                violations.append("would_violate_70hr_cycle")
            _append_segment(
                state,
                segments,
                waypoints,
                REST_10,
                DutyStatus.SB,
                "rest_10",
                "Mandatory 10-hour rest",
                leg.end_lat,
                leg.end_lng,
                add_waypoint=True,
            )
            continue

        drive_hours = max_drive.total_seconds() / 3600
        drive_miles = min(miles_left, drive_hours * AVG_SPEED_MPH)

        miles_before_fuel = state.miles_since_fuel
        if miles_before_fuel + drive_miles >= FUEL_INTERVAL_MILES - 0.001:
            miles_to_fuel = FUEL_INTERVAL_MILES - miles_before_fuel
            if miles_to_fuel > 0.001:
                partial_hours = miles_to_fuel / AVG_SPEED_MPH
                partial_duration = timedelta(hours=partial_hours)
                fraction = (miles_driven_on_leg + miles_to_fuel) / leg.distance_miles if leg.distance_miles else 0
                lat, lng = _interpolate(
                    leg.start_lat, leg.start_lng, leg.end_lat, leg.end_lng, min(1.0, fraction)
                )
                _append_segment(
                    state,
                    segments,
                    waypoints,
                    partial_duration,
                    DutyStatus.D,
                    "drive",
                    f"Driving on {leg.name}",
                    lat,
                    lng,
                )
                miles_left -= miles_to_fuel
                miles_driven_on_leg += miles_to_fuel
                state.miles_since_fuel += miles_to_fuel
            lat, lng = _interpolate(
                leg.start_lat,
                leg.start_lng,
                leg.end_lat,
                leg.end_lng,
                min(1.0, miles_driven_on_leg / leg.distance_miles) if leg.distance_miles else 0,
            )
            _append_segment(
                state,
                segments,
                waypoints,
                FUEL_DURATION,
                DutyStatus.ON,
                "fuel",
                "Fueling stop (every 1,000 miles)",
                lat,
                lng,
                add_waypoint=True,
            )
            state.miles_since_fuel = 0.0
            continue

        fraction = (miles_driven_on_leg + drive_miles) / leg.distance_miles if leg.distance_miles else 0
        lat, lng = _interpolate(
            leg.start_lat, leg.start_lng, leg.end_lat, leg.end_lng, min(1.0, fraction)
        )
        _append_segment(
            state,
            segments,
            waypoints,
            max_drive if drive_miles >= miles_left - 0.001 else timedelta(hours=drive_miles / AVG_SPEED_MPH),
            DutyStatus.D,
            "drive",
            f"Driving on {leg.name}",
            lat,
            lng,
        )
        miles_left -= drive_miles
        miles_driven_on_leg += drive_miles
        state.miles_since_fuel += drive_miles

    miles_remaining_on_leg[0] = 0.0


def plan_trip(
    trip_start_at: datetime,
    distance_to_pickup: float,
    distance_to_dropoff: float,
    current_cycle_used_hours: float,
    current_lat: float,
    current_lng: float,
    pickup_lat: float,
    pickup_lng: float,
    dropoff_lat: float,
    dropoff_lng: float,
    current_location: str = "",
    pickup_location: str = "",
    dropoff_location: str = "",
    initial_status: DutyStatus = DutyStatus.OFF,
    pre_trip_off_hours: float = 0.0,
    tz_name: str = "America/Chicago",
) -> TripPlanResult:
    """Plan a full trip with HOS-compliant segments."""
    tz = ZoneInfo(tz_name)
    if trip_start_at.tzinfo is None:
        trip_start_at = trip_start_at.replace(tzinfo=tz)
    else:
        trip_start_at = trip_start_at.astimezone(tz)

    state = DriverState(
        clock=trip_start_at,
        cycle_used=timedelta(hours=current_cycle_used_hours),
        last_rest_end=trip_start_at,
    )
    segments: list[PlannedSegment] = []
    waypoints: list[TripWaypoint] = []
    violations: list[str] = []

    if pre_trip_off_hours > 0:
        _append_segment(
            state,
            segments,
            waypoints,
            timedelta(hours=pre_trip_off_hours),
            DutyStatus.OFF,
            "off_duty",
            "Pre-trip off duty",
            current_lat,
            current_lng,
        )
    elif initial_status == DutyStatus.OFF:
        pass

    leg_a = RouteLeg(
        name="current to pickup",
        distance_miles=distance_to_pickup,
        start_lat=current_lat,
        start_lng=current_lng,
        end_lat=pickup_lat,
        end_lng=pickup_lng,
    )
    leg_b = RouteLeg(
        name="pickup to dropoff",
        distance_miles=distance_to_dropoff,
        start_lat=pickup_lat,
        start_lng=pickup_lng,
        end_lat=dropoff_lat,
        end_lng=dropoff_lng,
    )

    miles_a = [distance_to_pickup]
    _drive_leg(state, segments, waypoints, violations, leg_a, miles_a, 0.0)

    _append_segment(
        state,
        segments,
        waypoints,
        PICKUP_ON,
        DutyStatus.ON,
        "pickup",
        f"Pickup at {pickup_location or 'pickup location'}",
        pickup_lat,
        pickup_lng,
        add_waypoint=True,
    )

    miles_b = [distance_to_dropoff]
    _drive_leg(state, segments, waypoints, violations, leg_b, miles_b, distance_to_pickup)

    _append_segment(
        state,
        segments,
        waypoints,
        DROPOFF_ON,
        DutyStatus.ON,
        "dropoff",
        f"Dropoff at {dropoff_location or 'dropoff location'}",
        dropoff_lat,
        dropoff_lng,
        add_waypoint=True,
    )

    total_distance = distance_to_pickup + distance_to_dropoff
    if segments:
        total_duration = (segments[-1].end - segments[0].start).total_seconds() / 3600
    else:
        total_duration = 0.0

    days = split_segments_by_day(
        segments,
        tz,
        from_location=current_location,
        to_location=dropoff_location,
        total_distance_miles=total_distance,
    )

    return TripPlanResult(
        segments=segments,
        waypoints=waypoints,
        violations=violations,
        days=days,
        total_distance_miles=total_distance,
        total_duration_hours=round(total_duration, 2),
    )


def _day_end_local(d: datetime, tz: ZoneInfo) -> datetime:
    local = d.astimezone(tz)
    next_midnight = datetime.combine(local.date() + timedelta(days=1), time(0, 0, 0), tzinfo=tz)
    return next_midnight - timedelta(seconds=1)


def _next_midnight_local(d: datetime, tz: ZoneInfo) -> datetime:
    local = d.astimezone(tz)
    return datetime.combine(local.date() + timedelta(days=1), time(0, 0, 0), tzinfo=tz)


def split_segments_by_day(
    segments: list[PlannedSegment],
    tz: ZoneInfo,
    from_location: str = "",
    to_location: str = "",
    total_distance_miles: float = 0.0,
) -> list[TripDay]:
    """Split segments at strict midnight boundaries (23:59:59 / 00:00:00 local)."""
    if not segments:
        return []

    clipped: dict[str, list[PlannedSegment]] = {}

    for seg in segments:
        remaining_start = seg.start
        remaining_end = seg.end

        while remaining_start < remaining_end:
            local_start = remaining_start.astimezone(tz)
            day_key = local_start.date().isoformat()
            day_end = _day_end_local(remaining_start, tz)

            if remaining_end <= day_end:
                piece = PlannedSegment(
                    start=remaining_start,
                    end=remaining_end,
                    status=seg.status,
                    event_type=seg.event_type,
                    note=seg.note,
                    lat=seg.lat,
                    lng=seg.lng,
                )
                clipped.setdefault(day_key, []).append(piece)
                break

            piece = PlannedSegment(
                start=remaining_start,
                end=day_end,
                status=seg.status,
                event_type=seg.event_type,
                note=seg.note,
                lat=seg.lat,
                lng=seg.lng,
            )
            clipped.setdefault(day_key, []).append(piece)
            remaining_start = _next_midnight_local(remaining_start, tz)

    days: list[TripDay] = []
    sorted_dates = sorted(clipped.keys())

    for i, date_str in enumerate(sorted_dates):
        day_segments = clipped[date_str]
        totals = {s.value: 0.0 for s in DutyStatus}
        drive_miles = 0.0
        for seg in day_segments:
            hours = seg.duration.total_seconds() / 3600
            totals[seg.status.value] += hours
            if seg.status == DutyStatus.D:
                drive_miles += hours * AVG_SPEED_MPH

        totals = {k: round(v, 1) for k, v in totals.items()}

        days.append(
            TripDay(
                date=date_str,
                segments=day_segments,
                totals=totals,
                from_location=from_location,
                to_location=to_location,
                miles_driving=round(drive_miles, 1),
            )
        )

    return days
