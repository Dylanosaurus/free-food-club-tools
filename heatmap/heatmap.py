import argparse
import datetime as dt
from dataclasses import dataclass
from math import floor
from typing import List, Optional, Tuple

import numpy as np
import matplotlib.pyplot as plt
import csv

try:
    from zoneinfo import ZoneInfo  # Python 3.9+
except ImportError:  # pragma: no cover
    from backports.zoneinfo import ZoneInfo  # type: ignore

# External deps for ICS parsing and recurrence expansion
from icalendar import Calendar
import recurring_ical_events


@dataclass
class TimeRange:
    start: dt.datetime
    end: dt.datetime

    def clamp_to(self, other: "TimeRange") -> Optional["TimeRange"]:
        start = max(self.start, other.start)
        end = min(self.end, other.end)
        if start >= end:
            return None
        return TimeRange(start=start, end=end)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a weekly heatmap of average event count from an ICS calendar."
    )
    parser.add_argument(
        "--ics",
        type=str,
        default="cal.ics",
        help="Path to the input ICS file (default: cal.ics)",
    )
    parser.add_argument(
        "--slot-minutes",
        type=int,
        default=30,
        help="Time slot size in minutes (default: 30)",
    )
    parser.add_argument(
        "--start",
        type=str,
        default="2025-02-01",
        help="Start date (YYYY-MM-DD). Defaults to 2025-02-01.",
    )
    parser.add_argument(
        "--end",
        type=str,
        default="2025-09-30",
        help="End date (YYYY-MM-DD). Defaults to 2025-09-30.",
    )
    parser.add_argument(
        "--timezone",
        type=str,
        default="America/Chicago",
        help=(
            "IANA timezone name for normalization (e.g., America/Chicago). Defaults to Central."
        ),
    )
    parser.add_argument(
        "--output",
        type=str,
        default="weekly_heatmap_average.png",
        help="Output image filename for average event count heatmap (default: weekly_heatmap_average.png)",
    )
    parser.add_argument(
        "--output-likelihood",
        type=str,
        default="weekly_heatmap_likelihood.png",
        help="Output image filename for likelihood heatmap (default: weekly_heatmap_likelihood.png)",
    )
    parser.add_argument(
        "--cmap",
        type=str,
        default="Greens",
        help="Matplotlib colormap name (default: Greens)",
    )
    parser.add_argument(
        "--day-start",
        type=str,
        default="10:00",
        help="Day start time HH:MM (default: 10:00)",
    )
    parser.add_argument(
        "--day-end",
        type=str,
        default="22:00",
        help="Day end time HH:MM (default: 22:00)",
    )
    return parser.parse_args()


def load_calendar(path: str) -> Calendar:
    with open(path, "rb") as f:
        data = f.read()
    return Calendar.from_ical(data)


def ensure_aware(dt_like: dt.datetime, tz: Optional[ZoneInfo]) -> dt.datetime:
    if isinstance(dt_like, dt.date) and not isinstance(dt_like, dt.datetime):
        # All-day date → interpret as midnight at given tz
        dt_like = dt.datetime(dt_like.year, dt_like.month, dt_like.day)
    if dt_like.tzinfo is None:
        return dt_like.replace(tzinfo=tz) if tz else dt_like
    if tz is None:
        return dt_like
    return dt_like.astimezone(tz)


def to_comparable(dt_obj: dt.datetime, tz: Optional[ZoneInfo]) -> dt.datetime:
    """Return a datetime suitable for comparisons within this script.

    - If tz is provided, return timezone-aware datetime in that tz.
    - If tz is None, return a naive datetime. If input is aware, convert to UTC
      then drop tzinfo so all comparisons are naive and consistent.
    """
    if tz is not None:
        return ensure_aware(dt_obj, tz)
    # tz is None: produce naive
    if dt_obj.tzinfo is None:
        return dt_obj
    return dt_obj.astimezone(dt.timezone.utc).replace(tzinfo=None)


def compute_date_range(
    start_str: str,
    end_str: str,
    tz: Optional[ZoneInfo],
) -> TimeRange:
    start = dt.datetime.fromisoformat(start_str)
    start = start.replace(tzinfo=tz) if tz else start
    
    end = dt.datetime.fromisoformat(end_str)
    end = end.replace(tzinfo=tz) if tz else end
    # Interpret end as end of day
    end = end + dt.timedelta(days=1)

    # Normalize to the beginning of the minute for consistent slotting
    start = start.replace(second=0, microsecond=0)
    end = end.replace(second=0, microsecond=0)
    return TimeRange(start=start, end=end)


def expand_occurrences(cal: Calendar, window: TimeRange, tz: Optional[ZoneInfo]) -> List[TimeRange]:
    occurrences: List[TimeRange] = []
    for component in recurring_ical_events.of(cal).between(window.start, window.end):
        if not hasattr(component, "get"):
            continue
        dtstart = component.get("DTSTART") or component.get("DTSTART;VALUE=DATE")
        dtend = component.get("DTEND") or component.get("DTEND;VALUE=DATE")
        if dtstart is None:
            continue
        start_val = dtstart.dt  # type: ignore[attr-defined]
        end_val = (dtend.dt if dtend is not None else None)  # type: ignore[attr-defined]

        # Skip all-day events (date-only DTSTART)
        if isinstance(start_val, dt.date) and not isinstance(start_val, dt.datetime):
            continue

        # Normalize each datetime to be comparable within this run
        start_dt = to_comparable(start_val, tz)
        if end_val is None:
            # If no DTEND, use DTSTART + 1 hour as a heuristic
            end_dt = start_dt + dt.timedelta(hours=1)
        else:
            # If DTEND is date-only, skip as all-day or ambiguous
            if isinstance(end_val, dt.date) and not isinstance(end_val, dt.datetime):
                continue
            end_dt = to_comparable(end_val, tz)

        occ = TimeRange(start=start_dt, end=end_dt)
        # Also normalize the window endpoints for safe comparison
        win = TimeRange(start=to_comparable(window.start, tz), end=to_comparable(window.end, tz))
        clamped = occ.clamp_to(win)
        if clamped is not None:
            occurrences.append(clamped)
    return occurrences


def aggregate_weekly(
    occurrences: List[TimeRange], slot_minutes: int, tz: Optional[ZoneInfo]
) -> Tuple[np.ndarray, List[str], List[str]]:
    # Matrix: 7 rows (Sun..Sat), columns = slots_per_day
    slots_per_day = int((24 * 60) // slot_minutes)
    heatmap = np.zeros((7, slots_per_day), dtype=float)

    def slot_bounds_for(day: dt.date, slot_idx: int) -> TimeRange:
        midnight = dt.datetime(day.year, day.month, day.day, tzinfo=tz)
        start = midnight + dt.timedelta(minutes=slot_idx * slot_minutes)
        end = start + dt.timedelta(minutes=slot_minutes)
        return TimeRange(start=start, end=end)

    if not occurrences:
        # Nothing to aggregate
        return heatmap, ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], _build_time_labels(slots_per_day, slot_minutes)

    # Group occurrences by ISO week (year, week number) using the start time
    week_to_occ: dict[tuple[int, int], List[TimeRange]] = {}
    for occ in occurrences:
        iso = occ.start.isocalendar()  # year, week, weekday
        key = (iso.year, iso.week)
        week_to_occ.setdefault(key, []).append(occ)

    # Keep only weeks with at least 20 events
    kept_weeks = [key for key, items in week_to_occ.items() if len(items) >= 20]
    if not kept_weeks:
        return heatmap, ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], _build_time_labels(slots_per_day, slot_minutes)

    kept_occurrences: List[TimeRange] = []
    for key in kept_weeks:
        kept_occurrences.extend(week_to_occ[key])

    num_weeks = len(kept_weeks)
    print(f"Events used in heatmap after filtering: {len(kept_occurrences)}")

    for occ in kept_occurrences:
        current = occ.start
        while current < occ.end:
            day = current.date()
            weekday_monday0 = day.weekday()  # Mon=0..Sun=6
            weekday_sunday0 = (weekday_monday0 + 1) % 7  # Sun=0..Sat=6
            # Compute slots overlapping this day only
            first_slot = int((current.hour * 60 + current.minute) // slot_minutes)
            last_minute = (occ.end - dt.datetime(day.year, day.month, day.day, tzinfo=current.tzinfo)).total_seconds() / 60.0
            last_slot = int(min(max(0, np.ceil(max(0.0, last_minute) / slot_minutes) - 1), slots_per_day - 1))

            for slot_idx in range(max(0, first_slot), min(slots_per_day - 1, int(last_slot)) + 1):
                sb = slot_bounds_for(day, slot_idx)
                clamped = TimeRange(start=occ.start, end=occ.end).clamp_to(sb)
                if clamped is None:
                    continue
                overlap_minutes = (clamped.end - clamped.start).total_seconds() / 60.0
                # Round up fractional overlaps to whole-slot occurrences
                # fraction = 1.0 if overlap_minutes > 14.0 else 0.0
                fraction = overlap_minutes / 30.0
                heatmap[weekday_sunday0, slot_idx] += fraction

            # Move to next day midnight
            next_midnight = dt.datetime(day.year, day.month, day.day, tzinfo=current.tzinfo) + dt.timedelta(days=1)
            current = max(current, next_midnight)

    # Normalize by number of kept weeks to represent average event count per week
    heatmap = heatmap / float(num_weeks)
    print(float(num_weeks))

    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    time_labels = _build_time_labels(slots_per_day, slot_minutes)
    return heatmap, day_labels, time_labels


def aggregate_weekly_percentage(
    occurrences: List[TimeRange], slot_minutes: int, tz: Optional[ZoneInfo]
) -> Tuple[np.ndarray, List[str], List[str]]:
    """Calculate percentage of weeks that had events at each time slot."""
    # Matrix: 7 rows (Sun..Sat), columns = slots_per_day
    slots_per_day = int((24 * 60) // slot_minutes)
    heatmap = np.zeros((7, slots_per_day), dtype=float)

    def slot_bounds_for(day: dt.date, slot_idx: int) -> TimeRange:
        midnight = dt.datetime(day.year, day.month, day.day, tzinfo=tz)
        start = midnight + dt.timedelta(minutes=slot_idx * slot_minutes)
        end = start + dt.timedelta(minutes=slot_minutes)
        return TimeRange(start=start, end=end)

    if not occurrences:
        # Nothing to aggregate
        return heatmap, ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], _build_time_labels(slots_per_day, slot_minutes)

    # Group occurrences by ISO week (year, week number) using the start time
    week_to_occ: dict[tuple[int, int], List[TimeRange]] = {}
    for occ in occurrences:
        iso = occ.start.isocalendar()  # year, week, weekday
        key = (iso.year, iso.week)
        week_to_occ.setdefault(key, []).append(occ)

    # Keep only weeks with at least 20 events
    kept_weeks = [key for key, items in week_to_occ.items() if len(items) >= 20]
    if not kept_weeks:
        return heatmap, ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], _build_time_labels(slots_per_day, slot_minutes)

    num_weeks = len(kept_weeks)
    
    # For each week, track which time slots had events
    for week_key in kept_weeks:
        week_occurrences = week_to_occ[week_key]
        week_has_event = np.zeros((7, slots_per_day), dtype=bool)
        
        for occ in week_occurrences:
            current = occ.start
            while current < occ.end:
                day = current.date()
                weekday_monday0 = day.weekday()  # Mon=0..Sun=6
                weekday_sunday0 = (weekday_monday0 + 1) % 7  # Sun=0..Sat=6
                # Compute slots overlapping this day only
                first_slot = int((current.hour * 60 + current.minute) // slot_minutes)
                last_minute = (occ.end - dt.datetime(day.year, day.month, day.day, tzinfo=current.tzinfo)).total_seconds() / 60.0
                last_slot = int(min(max(0, np.ceil(max(0.0, last_minute) / slot_minutes) - 1), slots_per_day - 1))

                for slot_idx in range(max(0, first_slot), min(slots_per_day - 1, int(last_slot)) + 1):
                    sb = slot_bounds_for(day, slot_idx)
                    clamped = TimeRange(start=occ.start, end=occ.end).clamp_to(sb)
                    if clamped is None:
                        continue
                    overlap_minutes = (clamped.end - clamped.start).total_seconds() / 60.0
                    # Mark this slot as having an event if there's any overlap
                    if overlap_minutes > 0.0:
                        week_has_event[weekday_sunday0, slot_idx] = True

                # Move to next day midnight
                next_midnight = dt.datetime(day.year, day.month, day.day, tzinfo=current.tzinfo) + dt.timedelta(days=1)
                current = max(current, next_midnight)
        
        # Add this week's event presence to the total
        heatmap += week_has_event.astype(float)

    # Convert to percentage of weeks that had events at each time slot
    heatmap = heatmap / float(num_weeks)

    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    time_labels = _build_time_labels(slots_per_day, slot_minutes)
    return heatmap, day_labels, time_labels


def _build_time_labels(slots_per_day: int, slot_minutes: int) -> List[str]:
    labels: List[str] = []
    for slot_idx in range(slots_per_day):
        minutes = slot_idx * slot_minutes
        hour = minutes // 60
        minute = minutes % 60
        if minute == 0:
            hour12 = hour % 12
            ampm = "AM" if hour < 12 else "PM"
            labels.append(f"{12 if hour12 == 0 else hour12} {ampm}")
        else:
            labels.append("")  # keep sparse labels to reduce clutter
    return labels


def render_heatmap(
    heatmap: np.ndarray,
    day_labels: List[str],
    time_labels: List[str],
    output_path: str,
    cmap: str,
    annotate: bool = False,
):
    fig, ax = plt.subplots(figsize=(12, 16), constrained_layout=True)

    # Transpose so days are columns (x-axis) and times are rows (y-axis)
    data = heatmap.T
    im = ax.imshow(data, aspect="auto", cmap=cmap, origin="upper")

    # Grid aligned to cell boundaries
    nrows, ncols = data.shape
    # Horizontal gridlines (between time rows)
    ax.set_yticks(np.arange(-0.5, nrows, 1), minor=True)
    ax.grid(which="minor", axis="both", color="k", linestyle="-", linewidth=0.6, alpha=0.25)
    ax.tick_params(which="minor", bottom=False, left=False)
    # Vertical gridlines (between day columns)
    x_edges = np.arange(-0.5, ncols + 0.5, 1)
    ax.vlines(x_edges, -0.5, nrows - 0.5, colors="k", linewidth=0.8, alpha=0.25)
    # Explicit horizontal gridlines at row edges
    y_edges = np.arange(-0.5, nrows + 0.5, 1)
    ax.hlines(y_edges, -0.5, ncols - 0.5, colors="k", linewidth=0.8, alpha=0.25)

    # Place day ticks along x at column centers (labels centered)
    x_edge_ticks = np.arange(0, ncols, 1)
    ax.set_xticks(x_edge_ticks)
    ax.set_xticklabels(day_labels, ha="center", fontsize=20)

    # Place time ticks along y at row edges
    y_edge_ticks = np.arange(0, nrows, 1) - 0.5
    ax.set_yticks(y_edge_ticks)
    ax.set_yticklabels(time_labels, fontsize=20)

    # Increase tick label padding
    ax.tick_params(axis="x", which="major", pad=12)
    ax.tick_params(axis="y", which="major", pad=8)

    # Determine if this is a percentage heatmap based on the data range
    is_percentage = np.max(heatmap) <= 1.0 and np.min(heatmap) >= 0.0
    
    if annotate:
        vmin = float(np.nanmin(data))
        vmax = float(np.nanmax(data))
        vmid = (vmin + vmax) / 2.0
        for i in range(nrows):
            for j in range(ncols):
                val = data[i, j]
                color = "white" if val < vmid else "black"
                
                if is_percentage:
                    # For percentage heatmap, show percentage values
                    if val == 0.0:
                        label = " "
                    elif val == 1.0:
                        label = "100%"
                    else:
                        label = f"{val*100:.0f}%"
                else:
                    # For average heatmap, show average event count
                    label = f"{val:.1f}" if val >= 1 else " " 
                ax.text(j, i, label, ha="center", va="center", fontsize=20, color=color)
    
    if is_percentage:
        cbar_label = "Likelihood of Event"
        title = "Is an FF Event Happening?"
    else:
        cbar_label = "Average event count per week"
        title = "Average FF Events Per Week"
    
    cbar = fig.colorbar(im, ax=ax, label=cbar_label, fraction=0.035, pad=0.02)
    cbar.ax.tick_params(labelsize=20, pad=8)
    cbar.set_label(cbar_label, fontsize=25, labelpad=12)
    
    # Format tick labels as percentages for likelihood heatmaps
    if is_percentage:
        ticks = cbar.get_ticks()
        cbar.set_ticks(ticks)
        cbar.set_ticklabels([f"{int(tick*100)}%" for tick in ticks])
    
    ax.set_xlabel("Day of week", fontsize=30, labelpad=14)
    ax.set_ylabel("Time of day", fontsize=30, labelpad=14)
    ax.set_title(title, fontsize=40, pad=30)
    fig.savefig(output_path, dpi=200, bbox_inches="tight", pad_inches=0.4)
    plt.close(fig)


def _parse_hhmm_to_minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def export_csv(path: str, data: np.ndarray, day_labels: List[str], time_labels: List[str]) -> None:
    # data expected shape: 7 x slots (days x times). We'll export times as rows.
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        header = ["Time"] + day_labels
        writer.writerow(header)
        for idx, tlabel in enumerate(time_labels):
            row_vals = [tlabel] + [f"{float(data[day_idx, idx]):.2f}" for day_idx in range(data.shape[0])]
            writer.writerow(row_vals)


def main() -> None:
    args = parse_args()
    tz = ZoneInfo(args.timezone) if args.timezone else None

    cal = load_calendar(args.ics)
    window = compute_date_range(
        start_str=args.start,
        end_str=args.end,
        tz=tz,
    )
    occurrences = expand_occurrences(cal, window, tz)
    average_heatmap, day_labels, time_labels = aggregate_weekly(occurrences, args.slot_minutes, tz)
    
    # Calculate percentage heatmap for likelihood version
    percentage_heatmap, _, _ = aggregate_weekly_percentage(occurrences, args.slot_minutes, tz)

    # Compute slice for desired display range
    day_start_min = _parse_hhmm_to_minutes(args.day_start)
    day_end_min = _parse_hhmm_to_minutes(args.day_end)
    start_idx = max(0, int(np.floor(day_start_min / args.slot_minutes)))
    end_idx = min(len(time_labels), int(np.ceil(day_end_min / args.slot_minutes)))

    average_slice = average_heatmap[:, start_idx:end_idx]
    percentage_slice = percentage_heatmap[:, start_idx:end_idx]
    time_labels_slice = time_labels[start_idx:end_idx]

    # Export CSV (average event count data)
    export_csv("weekly_heatmap.csv", average_slice, day_labels, time_labels_slice)

    # Render average event count heatmap within range (force viridis and annotate values)
    render_heatmap(average_slice, day_labels, time_labels_slice, args.output, cmap="viridis", annotate=True)

    # Render likelihood heatmap (shows percentage of weeks with events)
    render_heatmap(percentage_slice, day_labels, time_labels_slice, args.output_likelihood, args.cmap)

    print(f"Saved heatmaps to {args.output} and {args.output_likelihood}")


if __name__ == "__main__":
    main()
