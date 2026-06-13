import type { DutyStatus, TripDay } from "../../types/trip";
import { pointsToPolylineString, segmentsToStepPoints } from "./dutyLine";

const HOUR_LABELS = [
  "Mid",
  "1",
  "2",
  "3",
  "4",
  "5",
  "6",
  "7",
  "8",
  "9",
  "10",
  "11",
  "Noon",
  "1",
  "2",
  "3",
  "4",
  "5",
  "6",
  "7",
  "8",
  "9",
  "10",
  "11",
  "Mid",
];

const ROW_LABELS = [
  "1. Off Duty",
  "2. Sleeper Berth",
  "3. Driving",
  "4. On Duty (not driving)",
];

interface LogGridProps {
  day: TripDay;
  gridWidth?: number;
  rowHeight?: number;
  labelWidth?: number;
  totalsWidth?: number;
}

export default function LogGrid({
  day,
  gridWidth = 720,
  rowHeight = 28,
  labelWidth = 130,
  totalsWidth = 70,
}: LogGridProps) {
  const gridHeight = rowHeight * 4;
  const totalWidth = labelWidth + gridWidth + totalsWidth;

  const points = segmentsToStepPoints(day.segments, day.date, gridWidth, rowHeight);
  const polyline = pointsToPolylineString(points);

  const statusOrder: DutyStatus[] = ["OFF", "SB", "D", "ON"];

  return (
    <div className="relative border border-black bg-white" style={{ width: totalWidth }}>
      {/* Hour header bar */}
      <div className="flex border-b border-black bg-black text-white" style={{ height: 28 }}>
        <div style={{ width: labelWidth }} className="shrink-0 border-r border-white" />
        <div className="flex flex-1" style={{ width: gridWidth }}>
          {HOUR_LABELS.map((label, i) => (
            <div
              key={`${label}-${i}`}
              className="flex flex-1 items-center justify-center border-r border-white text-[8px] font-bold leading-none"
            >
              {label}
            </div>
          ))}
        </div>
        <div
          style={{ width: totalsWidth }}
          className="flex shrink-0 items-center justify-center text-[7px] font-bold leading-tight text-center px-0.5"
        >
          Total Hours
        </div>
      </div>

      {/* Grid body */}
      <div className="relative flex">
        {/* Row labels */}
        <div style={{ width: labelWidth }} className="shrink-0 border-r border-black">
          {ROW_LABELS.map((label) => (
            <div
              key={label}
              style={{ height: rowHeight }}
              className="flex items-center border-b border-black px-1 text-[9px] font-semibold leading-tight"
            >
              {label}
            </div>
          ))}
        </div>

        {/* 96-column grid with tick marks */}
        <div className="relative" style={{ width: gridWidth, height: gridHeight }}>
          {/* Horizontal row lines */}
          {[0, 1, 2, 3, 4].map((i) => (
            <div
              key={`h-${i}`}
              className="absolute left-0 right-0 border-b border-black"
              style={{ top: i * rowHeight }}
            />
          ))}

          {/* Vertical tick marks — 96 columns */}
          {Array.from({ length: 97 }).map((_, i) => {
            const x = (i / 96) * gridWidth;
            const isHour = i % 4 === 0;
            const isHalf = i % 4 === 2;
            const tickHeight = isHour ? gridHeight : isHalf ? gridHeight * 0.6 : gridHeight * 0.3;
            return (
              <div
                key={`v-${i}`}
                className="absolute bottom-0 border-l border-black"
                style={{ left: x, height: tickHeight }}
              />
            );
          })}

          {/* SVG duty line overlay */}
          <svg
            className="absolute inset-0 overflow-visible pointer-events-none"
            width={gridWidth}
            height={gridHeight}
          >
            <polyline
              points={polyline}
              fill="none"
              stroke="#000"
              strokeWidth={2.5}
              strokeLinejoin="miter"
              strokeLinecap="square"
            />
          </svg>
        </div>

        {/* Totals column */}
        <div style={{ width: totalsWidth }} className="shrink-0 border-l border-black">
          {statusOrder.map((status) => (
            <div
              key={status}
              style={{ height: rowHeight }}
              className="flex items-center justify-center border-b border-black text-[10px] font-semibold"
            >
              {day.totals[status]?.toFixed(1) ?? "0.0"}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
