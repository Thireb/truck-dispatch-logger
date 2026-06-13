import type { TripDay } from "../../types/trip";
import LogGrid from "./LogGrid";

interface PaperLogSheetProps {
  day: TripDay;
}

function formatDate(dateStr: string): { month: string; day: string; year: string } {
  const d = new Date(`${dateStr}T12:00:00`);
  return {
    month: String(d.getMonth() + 1),
    day: String(d.getDate()),
    year: String(d.getFullYear()),
  };
}

export default function PaperLogSheet({ day }: PaperLogSheetProps) {
  const { month, day: dayNum, year } = formatDate(day.date);
  const onDutyToday = ((day.totals.D ?? 0) + (day.totals.ON ?? 0)).toFixed(1);

  return (
    <div className="mx-auto mb-8 max-w-[920px] border-2 border-black bg-white p-3 font-serif text-black shadow-lg print:shadow-none print:break-after-page">
      {/* Header */}
      <div className="mb-2 flex items-start justify-between gap-2">
        <h3 className="text-lg font-bold leading-tight">
          Drivers Daily Log
          <br />
          <span className="text-sm font-normal">(24 hours)</span>
        </h3>
        <div className="text-center text-sm">
          <span className="inline-block min-w-[2rem] border-b border-black px-1">{month}</span>
          {" / "}
          <span className="inline-block min-w-[2rem] border-b border-black px-1">{dayNum}</span>
          {" / "}
          <span className="inline-block min-w-[3rem] border-b border-black px-1">{year}</span>
        </div>
        <p className="max-w-[200px] text-[7px] leading-tight">
          Original - File at home terminal. Duplicate - Driver retains in his/her possession for 8 days.
        </p>
      </div>

      {/* From / To */}
      <div className="mb-2 space-y-1 text-xs">
        <div className="flex gap-2">
          <span className="shrink-0 font-semibold">From:</span>
          <span className="flex-1 border-b border-black">{day.from_location || "—"}</span>
        </div>
        <div className="flex gap-2">
          <span className="shrink-0 font-semibold">To:</span>
          <span className="flex-1 border-b border-black">{day.to_location || "—"}</span>
        </div>
      </div>

      {/* Mileage + carrier boxes */}
      <div className="mb-2 flex gap-3 text-[9px]">
        <div className="flex gap-2">
          <div className="border border-black px-2 py-1 text-center">
            <div className="font-semibold">Total Miles Driving Today</div>
            <div className="mt-1 min-h-[14px] text-sm font-bold">{day.miles_driving.toFixed(0)}</div>
          </div>
          <div className="border border-black px-2 py-1 text-center">
            <div className="font-semibold">Total Mileage Today</div>
            <div className="mt-1 min-h-[14px]">&nbsp;</div>
          </div>
          <div className="border border-black px-2 py-1">
            <div className="max-w-[180px] font-semibold leading-tight">
              Truck/Tractor and Trailer Numbers or License Plate(s)/State (show each unit)
            </div>
            <div className="mt-1 min-h-[24px]">&nbsp;</div>
          </div>
        </div>
        <div className="flex-1 space-y-1 text-[9px]">
          <div className="flex gap-1">
            <span className="shrink-0">Name of Carrier or Carriers</span>
            <span className="flex-1 border-b border-black">&nbsp;</span>
          </div>
          <div className="flex gap-1">
            <span className="shrink-0">Main Office Address</span>
            <span className="flex-1 border-b border-black">&nbsp;</span>
          </div>
          <div className="flex gap-1">
            <span className="shrink-0">Home Terminal Address</span>
            <span className="flex-1 border-b border-black">&nbsp;</span>
          </div>
        </div>
      </div>

      {/* 24-hour grid */}
      <LogGrid day={day} />

      {/* Remarks */}
      <div className="mt-2 border border-black">
        <div className="flex">
          <div className="w-24 shrink-0 border-r border-black p-1 text-[8px]">
            <div className="font-bold">Shipping Documents:</div>
            <div className="mt-2">DVL or Manifest No. or</div>
            <div className="mt-1">Shipper &amp; Commodity</div>
          </div>
          <div className="flex-1 p-1">
            <div className="text-[9px] font-bold">Remarks</div>
            <div className="min-h-[48px] text-[8px] leading-tight">
              {day.segments.map((s, i) => (
                <span key={i}>
                  {new Date(s.start).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })} {s.note}
                  {i < day.segments.length - 1 ? "; " : ""}
                </span>
              ))}
            </div>
          </div>
        </div>
        <p className="border-t border-black p-1 text-[7px] leading-tight">
          Enter name of place you reported and where released from work and when and where each change of duty
          occurred. Use time standard of home terminal.
        </p>
      </div>

      {/* Recap */}
      <div className="mt-2 border border-black text-[8px]">
        <div className="border-b border-black px-1 py-0.5 font-bold">Recap: Complete at end of day</div>
        <div className="grid grid-cols-[1fr_1fr_1fr_auto] gap-0">
          <div className="border-r border-black p-1">
            <div>On duty hours today, Total lines 3 &amp; 4</div>
            <div className="mt-1 font-bold">{onDutyToday}</div>
          </div>
          <div className="border-r border-black p-1">
            <div className="font-bold underline">70 Hour/ 8 Day Drivers</div>
            <div>A. Total hours on duty last 7 days including today.</div>
            <div className="mt-1 border-b border-black">&nbsp;</div>
            <div className="mt-1">B. Total hours available tomorrow 70 hr. minus A*</div>
            <div className="mt-1 border-b border-black">&nbsp;</div>
            <div className="mt-1">C. Total hours on duty last 8 days including today.</div>
            <div className="mt-1 border-b border-black">&nbsp;</div>
          </div>
          <div className="border-r border-black p-1">
            <div className="font-bold underline">60 Hour/ 7 Day Drivers</div>
            <div>A. Total hours on duty last 6 days including today.</div>
            <div className="mt-1 border-b border-black">&nbsp;</div>
            <div className="mt-1">B. Total hours available tomorrow 60 hr. minus A*</div>
            <div className="mt-1 border-b border-black">&nbsp;</div>
            <div className="mt-1">C. Total hours on duty last 7 days including today.</div>
            <div className="mt-1 border-b border-black">&nbsp;</div>
          </div>
          <div className="flex max-w-[120px] items-end p-1 text-[7px] leading-tight">
            *If you took 34 consecutive hours off duty you have 60/70 hours available
          </div>
        </div>
      </div>
    </div>
  );
}
