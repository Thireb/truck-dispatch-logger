import type { TripPlanRequest, TripPlanResponse } from "../types/trip";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

function formatApiError(status: number, body: unknown): string {
  if (body && typeof body === "object") {
    const record = body as Record<string, unknown>;
    if (typeof record.detail === "string") {
      return record.detail;
    }
    const fieldMessages = Object.entries(record)
      .flatMap(([field, value]) => {
        if (Array.isArray(value)) {
          return value.map((msg) => `${field}: ${String(msg)}`);
        }
        return [`${field}: ${String(value)}`];
      });
    if (fieldMessages.length > 0) {
      return fieldMessages.join(" ");
    }
  }
  return `Request failed (${status})`;
}

export async function planTrip(data: TripPlanRequest): Promise<TripPlanResponse> {
  const response = await fetch(`${API_BASE}/api/trips/plan/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(formatApiError(response.status, err));
  }
  return response.json();
}

export async function getTrip(tripId: string): Promise<TripPlanResponse> {
  const response = await fetch(`${API_BASE}/api/trips/${tripId}/`);
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(formatApiError(response.status, err));
  }
  return response.json();
}
