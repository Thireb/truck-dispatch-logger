export type DutyStatus = "OFF" | "SB" | "D" | "ON";

export interface TripSegment {
  start: string;
  end: string;
  status: DutyStatus;
  event_type: string;
  note: string;
  lat?: number | null;
  lng?: number | null;
}

export interface TripDay {
  date: string;
  segments: TripSegment[];
  totals: Record<DutyStatus, number>;
  from_location: string;
  to_location: string;
  miles_driving: number;
}

export interface TripWaypoint {
  lat: number;
  lng: number;
  type: string;
  at: string;
  note: string;
}

export interface TripPlanResponse {
  trip_id: string | null;
  total_distance_miles: number;
  total_duration_hours: number;
  violations: string[];
  route: { polyline: [number, number][]; source?: string };
  waypoints: TripWaypoint[];
  days: TripDay[];
  warnings?: string[];
}

export interface TripPlanRequest {
  current_location: string;
  pickup_location: string;
  dropoff_location: string;
  current_cycle_used_hours: number;
  trip_start_at: string;
  save?: boolean;
  pre_trip_off_hours?: number;
}
