"""Analyzer registry -- runs all analyzers and assembles results."""

from __future__ import annotations

from ..models import AnalysisResult, CrashReport
from .apple_intel import analyze as analyze_apple_intel
from .cpu import analyze as analyze_cpu
from .frequency import analyze as analyze_frequency
from .jetsam import analyze as analyze_jetsam
from .watchdog import analyze as analyze_watchdog


def run_all(reports: list[CrashReport]) -> AnalysisResult:
    """Run all analyzers and return combined results.

    Parameters
    ----------
    reports : list[CrashReport]
        Parsed crash reports.

    Returns
    -------
    AnalysisResult
        Combined analysis from all analyzers.
    """
    jetsam = analyze_jetsam(reports)
    cpu = analyze_cpu(reports)
    watchdog = analyze_watchdog(reports)
    frequency = analyze_frequency(reports)
    apple_intel = analyze_apple_intel(reports, jetsam, cpu)

    return AnalysisResult(
        jetsam=jetsam,
        cpu=cpu,
        watchdog=watchdog,
        frequency=frequency,
        apple_intel=apple_intel,
        total_reports_parsed=len(reports),
    )
