import { useState } from "react";
import TripForm from "./components/TripForm";
import RouteMap from "./components/RouteMap";
import PaperLogSheet from "./components/PaperLogSheet/PaperLogSheet";
import type { TripPlanResponse } from "./types/trip";

export default function App() {
  const [plan, setPlan] = useState<TripPlanResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  return (
    <div className="min-h-screen">
      <header className="no-print border-b border-slate-200 bg-white shadow-sm">
        <div className="mx-auto max-w-6xl px-4 py-4">
          <h1 className="text-2xl font-bold text-slate-900">HOS Trip Planner</h1>
          <p className="text-sm text-slate-600">
            FMCSA-compliant route scheduling with interactive map and DOT paper log sheets
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="no-print mb-6">
          <TripForm onResult={setPlan} onError={setError} onLoading={setLoading} />
          {loading && <p className="mt-3 text-sm text-blue-600">Calculating route and HOS schedule…</p>}
          {error && <p className="mt-3 rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700">{error}</p>}
        </div>

        {plan && (
          <>
            <div className="no-print mb-6 rounded-xl bg-white p-4 shadow-md">
              <h2 className="mb-3 text-lg font-semibold">Trip Summary</h2>
              <div className="grid gap-2 text-sm md:grid-cols-4">
                <div>
                  <span className="text-slate-500">Distance:</span>{" "}
                  <strong>{plan.total_distance_miles.toFixed(1)} mi</strong>
                </div>
                <div>
                  <span className="text-slate-500">Duration:</span>{" "}
                  <strong>{plan.total_duration_hours.toFixed(1)} hrs</strong>
                </div>
                <div>
                  <span className="text-slate-500">Days:</span> <strong>{plan.days.length}</strong>
                </div>
                <div>
                  <span className="text-slate-500">Trip ID:</span>{" "}
                  <strong>{plan.trip_id ?? "Not saved"}</strong>
                </div>
              </div>
              {plan.violations.length > 0 && (
                <div className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
                  Violations: {plan.violations.join(", ")}
                </div>
              )}
              {plan.warnings && plan.warnings.length > 0 && (
                <div className="mt-2 text-sm text-slate-600">{plan.warnings.join(" ")}</div>
              )}
            </div>

            <div className="no-print mb-8">
              <h2 className="mb-3 text-lg font-semibold">Route Map</h2>
              <RouteMap plan={plan} />
            </div>

            <section>
              <h2 className="no-print mb-4 text-lg font-semibold">Daily Log Sheets</h2>
              {plan.days.map((day) => (
                <PaperLogSheet key={day.date} day={day} />
              ))}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
