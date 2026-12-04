"""
Sleep analysis for Sleeply.

This module deliberately has NO Django imports. It works on plain
dictionaries so it can be unit tested with `python -m unittest` and reused
by any view.

Each night is a dict:
    {
        "date":     datetime.date          # the date the person woke up
        "duration": float                  # hours asleep
        "start":    datetime | None        # bedtime (timezone aware), if known
        "end":      datetime | None        # wake time (timezone aware), if known
        "source":   "auto" | "manual"
    }

The recommendations are general wellness guidance based on commonly cited
adult sleep guidance (about 7-9 hours, regular timing). They are not medical
advice.
"""

import math
from datetime import timedelta

# ---------------------------------------------------------------------------
# Tunable constants
# ---------------------------------------------------------------------------

TARGET_MIN_HOURS = 7.0       # lower end of the usual adult range
TARGET_MAX_HOURS = 9.0       # upper end of the usual adult range
MIN_NIGHTS_FOR_TRENDS = 3    # need at least this many nights for any insight
MERGE_GAP_MINUTES = 45       # sleep chunks closer than this are one night
MIN_SESSION_HOURS = 1.0      # ignore anything shorter when syncing
MAX_SESSION_HOURS = 16.0     # ignore anything longer when syncing


# ---------------------------------------------------------------------------
# Helpers for combining raw sessions coming from the phone
# ---------------------------------------------------------------------------

def merge_sessions(sessions, gap_minutes=MERGE_GAP_MINUTES):
    """
    Merge sleep chunks that are separated by a short gap.

    `sessions` is a list of (start, end) datetime tuples. Returns a new list
    of (start, end) tuples, sorted by start time. Overlapping chunks are
    always merged.
    """
    cleaned = [(s, e) for s, e in sessions if e > s]
    cleaned.sort(key=lambda pair: pair[0])

    merged = []
    for start, end in cleaned:
        if merged and start - merged[-1][1] <= timedelta(minutes=gap_minutes):
            previous_start, previous_end = merged[-1]
            merged[-1] = (previous_start, max(previous_end, end))
        else:
            merged.append((start, end))
    return merged


def estimate_quality(duration_hours, start=None):
    """
    Turn a duration (and bedtime, when known) into one of the labels the
    rest of the site already uses: Poor / Average / Good / Excellent.

    Auto-tracking from a phone cannot see sleep stages, so this is an
    estimate based on duration and bedtime only.
    """
    if duration_hours < 5.0:
        return "Poor"

    late_bedtime = False
    if start is not None:
        # Bedtime between 02:00 and 17:59 counts as very late for this score.
        late_bedtime = 2 <= start.hour < 18

    if duration_hours < 6.5:
        return "Average"

    if TARGET_MIN_HOURS <= duration_hours <= TARGET_MAX_HOURS:
        return "Good" if late_bedtime else "Excellent"

    if duration_hours > TARGET_MAX_HOURS + 1.5:
        return "Average"

    return "Good"


# ---------------------------------------------------------------------------
# Small statistics helpers
# ---------------------------------------------------------------------------

def _minutes_after_6pm(moment):
    """
    Minutes since 18:00 on a 24 h clock that starts at 18:00.

    Using 18:00 as the origin means a 23:30 bedtime and a 00:30 bedtime are
    1 hour apart instead of 23 hours apart, which is what we want when
    measuring consistency across midnight.
    """
    minutes = moment.hour * 60 + moment.minute
    return (minutes - 18 * 60) % (24 * 60)


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def _std_dev(values):
    if len(values) < 2:
        return 0.0
    average = _mean(values)
    return math.sqrt(sum((v - average) ** 2 for v in values) / len(values))


def _format_hours(hours):
    total_minutes = int(round(hours * 60))
    return f"{total_minutes // 60}h {total_minutes % 60:02d}m"


def _format_clock_from_6pm(minutes_after_6pm):
    total = int(round(minutes_after_6pm + 18 * 60)) % (24 * 60)
    hour, minute = divmod(total, 60)
    suffix = "AM" if hour < 12 else "PM"
    hour12 = hour % 12 or 12
    return f"{hour12}:{minute:02d} {suffix}"


def dedupe_nights(nights):
    """
    One entry per wake-up date. If both an automatic and a manual record
    exist for the same date, the automatic one wins because it was measured
    rather than typed in.
    """
    by_date = {}
    for night in nights:
        existing = by_date.get(night["date"])
        if existing is None:
            by_date[night["date"]] = night
        elif night.get("source") == "auto" and existing.get("source") != "auto":
            by_date[night["date"]] = night
    return [by_date[d] for d in sorted(by_date)]


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def analyze(nights):
    """
    Analyse recent nights and return a dictionary the templates can render.

    Keys:
        enough_data      bool
        nights_used      int
        headline         str
        summary          str
        average_hours    float
        trend_card       str   (text for the Duration Trend card)
        consistency_card str   (text for the Consistency card)
        lifestyle_card   str   (text for the Lifestyle Pattern card)
        recommendations  list of {"title": str, "body": str}
    """
    nights = dedupe_nights(nights)[-14:]  # most recent two weeks
    count = len(nights)

    if count < MIN_NIGHTS_FOR_TRENDS:
        return {
            "enough_data": False,
            "nights_used": count,
            "headline": "Sleeply is still learning your sleep.",
            "summary": (
                "Insights appear after at least "
                f"{MIN_NIGHTS_FOR_TRENDS} nights of data. "
                "Keep the app installed and open it each morning, "
                "and your sleep will be tracked automatically."
            ),
            "average_hours": round(_mean([n["duration"] for n in nights]), 1),
            "trend_card": "A trend needs a few more nights of data.",
            "consistency_card": "Bedtime consistency needs a few more nights.",
            "lifestyle_card": (
                "Lifestyle check-ins can be compared "
                "with your sleep records."
            ),
            "recommendations": [
                {
                    "title": "🌙 Give it a few nights",
                    "body": (
                        "Leave the phone near your bed, keep automatic "
                        "tracking enabled, and check back after "
                        f"{MIN_NIGHTS_FOR_TRENDS} nights."
                    ),
                }
            ],
        }

    durations = [n["duration"] for n in nights]
    average = _mean(durations)

    # ---- trend: most recent 7 vs the 7 before that -----------------------
    recent = durations[-7:]
    earlier = durations[-14:-7]
    recent_avg = _mean(recent)
    trend_delta = None
    if len(earlier) >= 3:
        trend_delta = recent_avg - _mean(earlier)

    if trend_delta is None:
        trend_card = (
            f"Your average over {len(recent)} nights is "
            f"{_format_hours(recent_avg)}."
        )
    elif abs(trend_delta) < 0.25:
        trend_card = (
            f"Average sleep is steady at about {_format_hours(recent_avg)}."
        )
    elif trend_delta > 0:
        trend_card = (
            f"Average sleep increased from {_format_hours(_mean(earlier))} "
            f"to {_format_hours(recent_avg)}."
        )
    else:
        trend_card = (
            f"Average sleep decreased from {_format_hours(_mean(earlier))} "
            f"to {_format_hours(recent_avg)}."
        )

    # ---- sleep debt over the last 7 nights ------------------------------
    sleep_debt = sum(max(0.0, TARGET_MIN_HOURS - d) for d in recent)

    # ---- timing consistency (needs real start/end times) ----------------
    bedtimes = [
        _minutes_after_6pm(n["start"]) for n in nights if n.get("start")
    ]
    waketimes = [
        (n["end"].hour * 60 + n["end"].minute)
        for n in nights if n.get("end")
    ]
    bed_spread = _std_dev(bedtimes) if len(bedtimes) >= MIN_NIGHTS_FOR_TRENDS else None
    wake_spread = _std_dev(waketimes) if len(waketimes) >= MIN_NIGHTS_FOR_TRENDS else None
    median_bed = (
        sorted(bedtimes)[len(bedtimes) // 2]
        if len(bedtimes) >= MIN_NIGHTS_FOR_TRENDS else None
    )

    if bed_spread is None:
        consistency_card = (
            "Bedtime consistency appears once enough automatic nights "
            "have been recorded."
        )
    elif bed_spread <= 30:
        consistency_card = (
            "Your bedtime is very regular, within about "
            f"{int(round(max(bed_spread, 10)))} minutes."
        )
    elif bed_spread <= 60:
        consistency_card = (
            "Your bedtime varies by about "
            f"{int(round(bed_spread))} minutes from night to night."
        )
    else:
        consistency_card = (
            "Your bedtime varies a lot, by about "
            f"{int(round(bed_spread))} minutes."
        )

    # ---- recommendations -------------------------------------------------
    recs = []

    if average < 6.0:
        recs.append({
            "title": "😴 Make more room for sleep",
            "body": (
                f"You average {_format_hours(average)}, well under the "
                f"{TARGET_MIN_HOURS:.0f}-{TARGET_MAX_HOURS:.0f} hours most "
                "adults need. Try moving bedtime 30 minutes earlier for "
                "a week. If you stay very tired despite longer sleep, "
                "consider talking to a doctor."
            ),
        })
    elif average < TARGET_MIN_HOURS:
        recs.append({
            "title": "🌙 Add a little more sleep",
            "body": (
                f"You average {_format_hours(average)}. Going to bed "
                "15 to 30 minutes earlier would bring you into the "
                "recommended range."
            ),
        })
    elif average > TARGET_MAX_HOURS + 0.5:
        recs.append({
            "title": "⏰ You may be sleeping longer than needed",
            "body": (
                f"You average {_format_hours(average)}. Sleeping much "
                "longer than usual can be a sign of poor-quality sleep. "
                "A fixed wake-up time and morning daylight can help."
            ),
        })
    else:
        recs.append({
            "title": "✅ Your sleep length looks healthy",
            "body": (
                f"You average {_format_hours(average)}, which is inside "
                "the usual 7 to 9 hour range. Keep it up."
            ),
        })

    if sleep_debt >= 3.0:
        recs.append({
            "title": "🔋 You have built up sleep debt",
            "body": (
                f"Across the last {len(recent)} nights you are about "
                f"{_format_hours(sleep_debt)} short of "
                f"{TARGET_MIN_HOURS:.0f} hours a night. Recover gradually "
                "with earlier nights instead of a long lie-in, which "
                "shifts your body clock."
            ),
        })

    if bed_spread is not None and bed_spread > 45:
        recs.append({
            "title": "🕰 Keep a regular bedtime",
            "body": (
                "Your bedtime shifts by about "
                f"{int(round(bed_spread))} minutes. A steadier bedtime and "
                "wake-up time, even on weekends, helps your body clock "
                "and usually improves sleep quality."
            ),
        })
    elif bed_spread is not None:
        recs.append({
            "title": "🕰 Protect your routine",
            "body": (
                "Your bedtime is quite consistent. Keeping the same "
                "schedule on weekends will protect that."
            ),
        })

    if median_bed is not None and median_bed >= 7 * 60:
        # 7 hours after 18:00 is 01:00.
        recs.append({
            "title": "📵 Wind down earlier in the evening",
            "body": (
                "Your typical bedtime is around "
                f"{_format_clock_from_6pm(median_bed)}. Dimming lights and "
                "putting screens away 30 to 60 minutes before bed can make "
                "it easier to fall asleep earlier."
            ),
        })

    if wake_spread is not None and wake_spread > 60:
        recs.append({
            "title": "☀ Anchor your wake-up time",
            "body": (
                "Your wake-up time varies by more than an hour. Getting "
                "up at the same time and getting daylight soon after "
                "helps set your body clock."
            ),
        })

    # ---- headline --------------------------------------------------------
    if trend_delta is not None and trend_delta >= 0.25 and average >= TARGET_MIN_HOURS - 0.5:
        headline = "Your sleep is trending in the right direction."
    elif trend_delta is not None and trend_delta <= -0.25:
        headline = "Your sleep has been getting shorter lately."
    elif average >= TARGET_MIN_HOURS and (bed_spread is None or bed_spread <= 45):
        headline = "Your sleep pattern looks consistent."
    elif average < TARGET_MIN_HOURS:
        headline = "You may not be getting enough sleep."
    else:
        headline = "Your sleep length is good, but your timing varies."

    summary = (
        f"Based on your last {count} nights, you averaged "
        f"{_format_hours(average)} of sleep."
    )

    return {
        "enough_data": True,
        "nights_used": count,
        "headline": headline,
        "summary": summary,
        "average_hours": round(average, 1),
        "trend_card": trend_card,
        "consistency_card": consistency_card,
        "lifestyle_card": (
            "Lifestyle check-ins can be compared "
            "with your sleep records."
        ),
        "recommendations": recs[:4],
    }
