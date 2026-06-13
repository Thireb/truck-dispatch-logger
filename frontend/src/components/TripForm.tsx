import { useState, type FormEvent } from "react";
import { planTrip } from "../api/trips";
import type { TripPlanResponse } from "../types/trip";

interface TripFormProps {
  onResult: (result: TripPlanResponse) => void;
  onError: (message: string) => void;
  onLoading: (loading: boolean) => void;
}

function toLocalISO(date: string, time: string): string {
  const dt = new Date(`${date}T${time}`);
  return dt.toISOString();
}

export default function TripForm({ onResult, onError, onLoading }: TripFormProps) {
  const today = new Date().toISOString().slice(0, 10);
  const [currentLocation, setCurrentLocation] = useState("Chicago, IL");
  const [pickupLocation, setPickupLocation] = useState("Indianapolis, IN");
  const [dropoffLocation, setDropoffLocation] = useState("Detroit, MI");
  const [cycleUsed, setCycleUsed] = useState("0");
  const [tripDate, setTripDate] = useState(today);
  const [tripTime, setTripTime] = useState("06:00");
  const [savePlan, setSavePlan] = useState(false);
  const [preTripOff, setPreTripOff] = useState("0");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    onLoading(true);
    onError("");
    try {
      const result = await planTrip({
        current_location: currentLocation,
        pickup_location: pickupLocation,
        dropoff_location: dropoffLocation,
        current_cycle_used_hours: parseFloat(cycleUsed),
        trip_start_at: toLocalISO(tripDate, tripTime),
        save: savePlan,
        pre_trip_off_hours: parseFloat(preTripOff) || 0,
      });
      onResult(result);
    } catch (err) {
      onError(err instanceof Error ? err.message : "Failed to plan trip");
    } finally {
      onLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="rounded-xl bg-white p-6 shadow-md">
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Plan Trip</h2>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Current Location</span>
          <input
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={currentLocation}
            onChange={(e) => setCurrentLocation(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Pickup Location</span>
          <input
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={pickupLocation}
            onChange={(e) => setPickupLocation(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Dropoff Location</span>
          <input
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={dropoffLocation}
            onChange={(e) => setDropoffLocation(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Current Cycle Used (hrs)</span>
          <input
            type="number"
            min="0"
            max="70"
            step="0.5"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={cycleUsed}
            onChange={(e) => setCycleUsed(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Trip Start Date</span>
          <input
            type="date"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={tripDate}
            onChange={(e) => setTripDate(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Trip Start Time</span>
          <input
            type="time"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={tripTime}
            onChange={(e) => setTripTime(e.target.value)}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Pre-Trip Off Duty (hrs)</span>
          <input
            type="number"
            min="0"
            step="0.5"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            value={preTripOff}
            onChange={(e) => setPreTripOff(e.target.value)}
          />
        </label>
        <label className="flex items-center gap-2 self-end pb-2">
          <input
            type="checkbox"
            checked={savePlan}
            onChange={(e) => setSavePlan(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          <span className="text-sm font-medium text-slate-600">Save this plan</span>
        </label>
      </div>
      <button
        type="submit"
        className="mt-6 rounded-lg bg-blue-600 px-6 py-2.5 font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
      >
        Calculate HOS Schedule
      </button>
    </form>
  );
}
