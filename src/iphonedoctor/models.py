"""Data models for iPhone diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path


class Severity(Enum):
    """Recommendation severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class DeviceInfo:
    """Basic device identification."""

    name: str
    model_id: str
    model_name: str
    ios_version: str
    build_number: str
    udid: str


@dataclass
class BatteryInfo:
    """Battery health and status."""

    current_capacity: int
    design_capacity: int
    cycle_count: int
    is_charging: bool
    health_percent: float


@dataclass
class StorageInfo:
    """Disk usage stats."""

    total_gb: float
    used_gb: float
    free_gb: float
    percent_used: float


@dataclass
class CrashReport:
    """A parsed .ips crash report."""

    path: Path
    process: str
    bundle_id: str | None = None
    timestamp: datetime | None = None
    exception_type: str | None = None
    exception_subtype: str | None = None
    termination_namespace: str | None = None
    termination_reason: str | None = None
    report_type: str = "unknown"
    raw_header: dict | None = None


@dataclass
class CpuViolation:
    """A CPU resource violation event."""

    process: str
    cpu_percent: float | None = None
    duration_seconds: float | None = None
    timestamp: datetime | None = None


@dataclass
class WatchdogTimeout:
    """A watchdog timeout kill."""

    process: str
    timestamp: datetime | None = None


@dataclass
class JetsamAnalysis:
    """Results of Jetsam memory kill analysis."""

    total_events: int = 0
    top_memory_hogs: list[tuple[str, float]] = field(default_factory=list)
    apple_intel_memory_mb: float = 0.0


@dataclass
class CpuAnalysis:
    """Results of CPU resource violation analysis."""

    total_violations: int = 0
    top_offenders: list[tuple[str, int]] = field(default_factory=list)
    apple_intel_violations: list[CpuViolation] = field(default_factory=list)


@dataclass
class WatchdogAnalysis:
    """Results of watchdog timeout analysis."""

    total_timeouts: int = 0
    by_process: dict[str, int] = field(default_factory=dict)


@dataclass
class FrequencyAnalysis:
    """Crash frequency breakdown."""

    total_crashes: int = 0
    top_crashing_apps: list[tuple[str, int]] = field(default_factory=list)
    crashes_per_day: dict[str, int] = field(default_factory=dict)
    date_range_days: int = 0


@dataclass
class AppleIntelAnalysis:
    """Apple Intelligence resource drain analysis."""

    total_events: int = 0
    jetsam_memory_mb: float = 0.0
    cpu_violations: int = 0
    crash_count: int = 0
    processes_seen: dict[str, int] = field(default_factory=dict)
    is_significant_drain: bool = False


@dataclass
class AnalysisResult:
    """Combined analysis from all analyzers."""

    jetsam: JetsamAnalysis
    cpu: CpuAnalysis
    watchdog: WatchdogAnalysis
    frequency: FrequencyAnalysis
    apple_intel: AppleIntelAnalysis
    total_reports_parsed: int = 0


@dataclass
class Recommendation:
    """An actionable fix recommendation."""

    title: str
    severity: Severity
    description: str
    steps: list[str] = field(default_factory=list)
