"""Apple Intelligence on-device ML resource drain analysis."""

from __future__ import annotations

from collections import Counter

from ..constants import APPLE_INTELLIGENCE_PROCESSES
from ..models import (
    AppleIntelAnalysis,
    CpuAnalysis,
    CrashReport,
    JetsamAnalysis,
)


def analyze(
    reports: list[CrashReport],
    jetsam: JetsamAnalysis,
    cpu: CpuAnalysis,
) -> AppleIntelAnalysis:
    """Analyze Apple Intelligence resource drain across all report types.

    Parameters
    ----------
    reports : list[CrashReport]
        All parsed crash reports.
    jetsam : JetsamAnalysis
        Pre-computed Jetsam analysis.
    cpu : CpuAnalysis
        Pre-computed CPU analysis.

    Returns
    -------
    AppleIntelAnalysis
        Apple Intelligence impact assessment.
    """
    process_counts: Counter[str] = Counter()

    # Count AI-related crashes
    ai_crash_count = 0
    for report in reports:
        if report.process in APPLE_INTELLIGENCE_PROCESSES:
            process_counts[report.process] += 1
            ai_crash_count += 1

    ai_cpu_violations = len(cpu.apple_intel_violations)
    ai_memory_mb = jetsam.apple_intel_memory_mb

    total_events = ai_crash_count + ai_cpu_violations
    is_significant = (
        total_events > 15
        or ai_cpu_violations > 3
        or ai_memory_mb > 200
        or (
            jetsam.total_events > 0
            and ai_memory_mb > 100
        )
    )

    return AppleIntelAnalysis(
        total_events=total_events,
        jetsam_memory_mb=ai_memory_mb,
        cpu_violations=ai_cpu_violations,
        crash_count=ai_crash_count,
        processes_seen=dict(process_counts.most_common()),
        is_significant_drain=is_significant,
    )
