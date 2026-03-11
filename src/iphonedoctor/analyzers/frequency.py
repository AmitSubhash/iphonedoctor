"""Crash frequency analysis."""

from __future__ import annotations

from collections import Counter

from ..models import CrashReport, FrequencyAnalysis


def analyze(reports: list[CrashReport]) -> FrequencyAnalysis:
    """Analyze crash frequency patterns.

    Parameters
    ----------
    reports : list[CrashReport]
        All parsed crash reports.

    Returns
    -------
    FrequencyAnalysis
        Frequency breakdown and trends.
    """
    if not reports:
        return FrequencyAnalysis()

    process_counts: Counter[str] = Counter()
    daily_counts: Counter[str] = Counter()
    dates_seen: list[int] = []

    for report in reports:
        process_counts[report.process] += 1
        if report.timestamp:
            day_str = report.timestamp.strftime("%Y-%m-%d")
            daily_counts[day_str] += 1
            dates_seen.append(report.timestamp.toordinal())

    date_range = 0
    if dates_seen:
        date_range = max(dates_seen) - min(dates_seen) + 1

    return FrequencyAnalysis(
        total_crashes=len(reports),
        top_crashing_apps=process_counts.most_common(15),
        crashes_per_day=dict(sorted(daily_counts.items())),
        date_range_days=date_range,
    )
