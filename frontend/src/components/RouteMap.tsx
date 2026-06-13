import { MapContainer, Marker, Polyline, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";
import type { TripPlanResponse } from "../types/trip";

const markerColors: Record<string, string> = {
  pickup: "#22c55e",
  dropoff: "#ef4444",
  break_30: "#eab308",
  fuel: "#3b82f6",
  rest_10: "#a855f7",
  restart_34: "#a855f7",
};

function createIcon(color: string) {
  return L.divIcon({
    className: "",
    html: `<div style="background:${color};width:14px;height:14px;border-radius:50%;border:2px solid white;box-shadow:0 1px 3px rgba(0,0,0,0.4)"></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  });
}

interface RouteMapProps {
  plan: TripPlanResponse;
}

export default function RouteMap({ plan }: RouteMapProps) {
  const polyline = plan.route.polyline ?? [];
  const center: [number, number] =
    polyline.length > 0 ? [polyline[0][0], polyline[0][1]] : [39.8283, -98.5795];

  return (
    <div className="overflow-hidden rounded-xl shadow-md">
      <MapContainer center={center} zoom={5} className="h-[420px] w-full" scrollWheelZoom>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {polyline.length > 1 && (
          <Polyline positions={polyline.map(([lat, lng]) => [lat, lng] as [number, number])} color="#2563eb" weight={4} />
        )}
        {plan.waypoints.map((wp, i) => (
          <Marker
            key={`${wp.type}-${i}`}
            position={[wp.lat, wp.lng]}
            icon={createIcon(markerColors[wp.type] ?? "#64748b")}
          >
            <Popup>
              <strong>{wp.type.replace(/_/g, " ")}</strong>
              <br />
              {new Date(wp.at).toLocaleString()}
              <br />
              {wp.note}
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
