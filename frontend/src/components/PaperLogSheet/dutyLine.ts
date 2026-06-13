import type { DutyStatus, TripSegment } from "../../types/trip";

export interface Point {
  x: number;
  y: number;
}

const ROW_Y: Record<DutyStatus, number> = { OFF: 1, SB: 2, D: 3, ON: 4 };

export function minutesFromMidnight(iso: string, dayDate: string): number {
  const d = new Date(iso);
  const dayStart = new Date(`${dayDate}T00:00:00`);
  return Math.max(0, Math.min(1440, (d.getTime() - dayStart.getTime()) / 60000));
}

export function timeToX(iso: string, dayDate: string, gridWidth: number): number {
  const minutes = minutesFromMidnight(iso, dayDate);
  return (minutes / 1440) * gridWidth;
}

export function rowCenterY(row: number, rowHeight: number): number {
  return (row - 0.5) * rowHeight;
}

export function segmentsToStepPoints(
  segments: TripSegment[],
  dayDate: string,
  gridWidth: number,
  rowHeight: number,
): Point[] {
  const points: Point[] = [];
  let prevStatus: DutyStatus | null = null;

  for (const seg of segments) {
    const xStart = timeToX(seg.start, dayDate, gridWidth);
    const xEnd = timeToX(seg.end, dayDate, gridWidth);
    const y = rowCenterY(ROW_Y[seg.status], rowHeight);

    if (prevStatus !== null && prevStatus !== seg.status) {
      const yPrev = rowCenterY(ROW_Y[prevStatus], rowHeight);
      points.push({ x: xStart, y: yPrev });
      points.push({ x: xStart, y });
    } else if (points.length === 0) {
      points.push({ x: xStart, y });
    }

    points.push({ x: xEnd, y });
    prevStatus = seg.status;
  }

  return points;
}

export function pointsToPolylineString(points: Point[]): string {
  return points.map((p) => `${p.x},${p.y}`).join(" ");
}
