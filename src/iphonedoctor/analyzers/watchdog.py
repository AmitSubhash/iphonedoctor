"""Watchdog timeout (0x8BADF00D) analysis."""

from __future__ import annotations

from collections import Counter

from ..models import CrashReport, WatchdogAnalysis


def analyze(reports: list[CrashReport]) -> WatchdogAnalysis:
    """Analyze watchdog timeout kills.

    Parameters
    ----------
    reports : list[CrashReport]
        All parsed crash reports.

    Returns
    -------
    WatchdogAnalysis
        Watchdog timeout findings.
    """
    watchdog_reports = [r for r in reports if r.report_type == "watchdog"]

    if not watchdog_reports:
        return WatchdogAnalysis()

    process_counts: Counter[str] = Counter()
    for report in watchdog_reports:
        process_counts[report.process] += 1

    return WatchdogAnalysis(
        total_timeouts=len(watchdog_reports),
        by_process=dict(process_counts.most_common()),
    )
