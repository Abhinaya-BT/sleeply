"""Unit tests for sleep/analysis.py. They need no database and no Django:

    python -m unittest sleep.test_analysis
"""

import unittest
from datetime import date, datetime, timedelta, timezone

from sleep import analysis

IST = timezone(timedelta(hours=5, minutes=30))


def night(days_ago, hours, bed_hour=23, bed_minute=0, source="auto", with_times=True):
    wake_day = date(2026, 12, 3) - timedelta(days=days_ago)
    start = datetime(wake_day.year, wake_day.month, wake_day.day, bed_hour, bed_minute, tzinfo=IST)
    start -= timedelta(days=1) if bed_hour >= 12 else timedelta(0)
    end = start + timedelta(hours=hours)
    return {
        "date": wake_day,
        "duration": hours,
        "start": start if with_times else None,
        "end": end if with_times else None,
        "source": source,
    }


class MergeSessionsTests(unittest.TestCase):
    def t(self, h, m=0, day=3):
        return datetime(2026, 12, day, h, m, tzinfo=IST)

    def test_short_gap_is_merged(self):
        result = analysis.merge_sessions([(self.t(0), self.t(3)), (self.t(3, 20), self.t(7))])
        self.assertEqual(result, [(self.t(0), self.t(7))])

    def test_long_gap_is_kept_separate(self):
        result = analysis.merge_sessions([(self.t(0), self.t(3)), (self.t(5), self.t(7))])
        self.assertEqual(len(result), 2)

    def test_unsorted_and_overlapping(self):
        result = analysis.merge_sessions([(self.t(4), self.t(8)), (self.t(1), self.t(5))])
        self.assertEqual(result, [(self.t(1), self.t(8))])

    def test_invalid_chunks_dropped(self):
        self.assertEqual(analysis.merge_sessions([(self.t(5), self.t(5)), (self.t(6), self.t(4))]), [])


class QualityTests(unittest.TestCase):
    def test_labels(self):
        bed = datetime(2026, 12, 2, 23, 0, tzinfo=IST)
        self.assertEqual(analysis.estimate_quality(4.0, bed), "Poor")
        self.assertEqual(analysis.estimate_quality(6.0, bed), "Average")
        self.assertEqual(analysis.estimate_quality(8.0, bed), "Excellent")
        self.assertEqual(analysis.estimate_quality(6.8, bed), "Good")
        self.assertEqual(analysis.estimate_quality(11.5, bed), "Average")

    def test_very_late_bedtime_downgrades(self):
        late = datetime(2026, 12, 3, 3, 0, tzinfo=IST)
        self.assertEqual(analysis.estimate_quality(8.0, late), "Good")


class AnalyzeTests(unittest.TestCase):
    def test_not_enough_data(self):
        result = analysis.analyze([night(1, 7.5), night(2, 7.0)])
        self.assertFalse(result["enough_data"])
        self.assertEqual(result["nights_used"], 2)
        self.assertTrue(result["recommendations"])

    def test_empty(self):
        result = analysis.analyze([])
        self.assertFalse(result["enough_data"])
        self.assertEqual(result["average_hours"], 0.0)

    def test_healthy_regular_sleeper(self):
        nights = [night(i, 7.8, 23, 0) for i in range(1, 8)]
        result = analysis.analyze(nights)
        self.assertTrue(result["enough_data"])
        self.assertEqual(result["headline"], "Your sleep pattern looks consistent.")
        titles = " ".join(r["title"] for r in result["recommendations"])
        self.assertIn("healthy", titles)
        self.assertIn("Protect your routine", titles)

    def test_short_sleeper_gets_more_sleep_advice_and_debt(self):
        nights = [night(i, 5.0, 1, 0) for i in range(1, 8)]
        result = analysis.analyze(nights)
        titles = " ".join(r["title"] for r in result["recommendations"])
        self.assertIn("more room for sleep", titles)
        self.assertIn("sleep debt", titles)

    def test_irregular_bedtime_detected_across_midnight(self):
        beds = [(22, 0), (1, 30), (23, 0), (2, 0), (22, 30)]
        nights = [night(i + 1, 7.5, h, m) for i, (h, m) in enumerate(beds)]
        result = analysis.analyze(nights)
        titles = " ".join(r["title"] for r in result["recommendations"])
        self.assertIn("regular bedtime", titles)

    def test_bedtimes_across_midnight_are_not_treated_as_far_apart(self):
        nights = [night(1, 7.5, 23, 30), night(2, 7.5, 0, 30), night(3, 7.5, 23, 45), night(4, 7.5, 0, 15)]
        result = analysis.analyze(nights)
        self.assertNotIn("regular bedtime", " ".join(r["title"] for r in result["recommendations"]))

    def test_improving_trend(self):
        older = [night(i, 6.0) for i in range(8, 15)]
        newer = [night(i, 7.6) for i in range(1, 8)]
        result = analysis.analyze(older + newer)
        self.assertIn("right direction", result["headline"])
        self.assertIn("increased", result["trend_card"])

    def test_declining_trend(self):
        older = [night(i, 8.0) for i in range(8, 15)]
        newer = [night(i, 6.5) for i in range(1, 8)]
        result = analysis.analyze(older + newer)
        self.assertIn("shorter", result["headline"])
        self.assertIn("decreased", result["trend_card"])

    def test_manual_records_without_times_still_work(self):
        nights = [night(i, 7.0, with_times=False, source="manual") for i in range(1, 6)]
        result = analysis.analyze(nights)
        self.assertTrue(result["enough_data"])
        self.assertIn("appears once enough automatic nights", result["consistency_card"])

    def test_auto_wins_over_manual_for_same_date(self):
        manual = night(1, 4.0, source="manual", with_times=False)
        auto = night(1, 8.0, source="auto")
        deduped = analysis.dedupe_nights([manual, auto])
        self.assertEqual(len(deduped), 1)
        self.assertEqual(deduped[0]["duration"], 8.0)
        deduped = analysis.dedupe_nights([auto, manual])
        self.assertEqual(deduped[0]["duration"], 8.0)

    def test_late_median_bedtime_advice(self):
        nights = [night(i, 7.5, 2, 0) for i in range(1, 8)]
        titles = " ".join(r["title"] for r in analysis.analyze(nights)["recommendations"])
        self.assertIn("Wind down", titles)

    def test_never_more_than_four_recommendations(self):
        nights = [night(i, 4.5, 3, 0) for i in range(1, 8)]
        self.assertLessEqual(len(analysis.analyze(nights)["recommendations"]), 4)


if __name__ == "__main__":
    unittest.main()
