"""Recommendation engine -- generates actionable fixes from analysis results."""

from __future__ import annotations

from .constants import THRESHOLDS
from .models import (
    AnalysisResult,
    BatteryInfo,
    DeviceInfo,
    Recommendation,
    Severity,
    StorageInfo,
)


def generate(
    device: DeviceInfo,
    battery: BatteryInfo,
    storage: StorageInfo,
    analysis: AnalysisResult,
) -> list[Recommendation]:
    """Generate prioritized fix recommendations.

    Parameters
    ----------
    device : DeviceInfo
        Device metadata.
    battery : BatteryInfo
        Battery health data.
    storage : StorageInfo
        Storage usage data.
    analysis : AnalysisResult
        Combined analyzer output.

    Returns
    -------
    list[Recommendation]
        Recommendations sorted by severity (critical first).
    """
    recs: list[Recommendation] = []

    # Apple Intelligence drain
    if analysis.apple_intel.is_significant_drain:
        procs = ", ".join(analysis.apple_intel.processes_seen.keys())
        recs.append(Recommendation(
            title="Apple Intelligence draining resources",
            severity=Severity.HIGH,
            description=(
                f"On-device ML processes ({procs}) are consuming excessive "
                f"CPU and memory ({analysis.apple_intel.jetsam_memory_mb:.0f} MB RAM, "
                f"{analysis.apple_intel.cpu_violations} CPU violations)."
            ),
            steps=[
                "Settings > Apple Intelligence & Siri > Turn off Apple Intelligence",
                "Settings > Siri & Search > Disable 'Suggestions in Search'",
                "Settings > Siri & Search > Disable 'Suggestions on Lock Screen'",
                "Restart your iPhone after making changes",
            ],
        ))

    # Battery health
    if battery.health_percent < THRESHOLDS["battery_health_critical"]:
        recs.append(Recommendation(
            title="Battery health degraded",
            severity=Severity.CRITICAL,
            description=(
                f"Battery health is at {battery.health_percent}% "
                f"({battery.cycle_count} charge cycles). "
                "Apple recommends replacement below 80%."
            ),
            steps=[
                "Check: Settings > Battery > Battery Health & Charging",
                "Visit Apple Store or authorized service provider for battery replacement",
                "Enable Optimized Battery Charging to slow future degradation",
            ],
        ))
    elif battery.cycle_count > THRESHOLDS["battery_cycles_high"]:
        recs.append(Recommendation(
            title="High battery cycle count",
            severity=Severity.MEDIUM,
            description=(
                f"Battery has {battery.cycle_count} charge cycles. "
                "Monitor health closely."
            ),
            steps=[
                "Check: Settings > Battery > Battery Health & Charging",
                "Enable Optimized Battery Charging if not already on",
                "Avoid charging above 80% or draining below 20% when possible",
            ],
        ))
    elif battery.cycle_count > THRESHOLDS["battery_cycles_medium"]:
        recs.append(Recommendation(
            title="Moderate battery wear",
            severity=Severity.LOW,
            description=(
                f"Battery has {battery.cycle_count} charge cycles. "
                "Still healthy but worth monitoring."
            ),
            steps=[
                "Enable Optimized Battery Charging: Settings > Battery > Battery Health",
            ],
        ))

    # Jetsam memory pressure
    if analysis.jetsam.total_events >= THRESHOLDS["jetsam_critical"]:
        recs.append(Recommendation(
            title="Severe memory pressure",
            severity=Severity.CRITICAL,
            description=(
                f"{analysis.jetsam.total_events} memory kill events detected. "
                "iOS is aggressively killing apps due to low memory."
            ),
            steps=[
                "Close unused apps from the app switcher",
                "Delete or offload apps you rarely use",
                "Settings > General > iPhone Storage > Review recommendations",
                "Restart your iPhone to clear leaked memory",
            ],
        ))
    elif analysis.jetsam.total_events >= THRESHOLDS["jetsam_high"]:
        recs.append(Recommendation(
            title="Memory pressure detected",
            severity=Severity.HIGH,
            description=(
                f"{analysis.jetsam.total_events} memory kill events. "
                "Apps are being forcefully terminated."
            ),
            steps=[
                "Close background apps you are not using",
                "Restart your iPhone to free memory",
                "Check for memory-heavy apps in Settings > General > iPhone Storage",
            ],
        ))

    # Watchdog timeouts (UI freezes)
    if analysis.watchdog.total_timeouts >= THRESHOLDS["watchdog_high"]:
        frozen_apps = ", ".join(analysis.watchdog.by_process.keys())
        recs.append(Recommendation(
            title="Frequent app freezes detected",
            severity=Severity.HIGH,
            description=(
                f"{analysis.watchdog.total_timeouts} watchdog timeout kills. "
                f"Affected apps: {frozen_apps}. "
                "These are the stutters/freezes you experience."
            ),
            steps=[
                "Update affected apps to the latest version",
                "Delete and reinstall apps that freeze frequently",
                "If system-wide, check for iOS update in Settings > General > Software Update",
            ],
        ))
    elif analysis.watchdog.total_timeouts >= THRESHOLDS["watchdog_medium"]:
        recs.append(Recommendation(
            title="Occasional app freezes",
            severity=Severity.MEDIUM,
            description=f"{analysis.watchdog.total_timeouts} watchdog timeout kills detected.",
            steps=[
                "Update affected apps",
                "Restart your iPhone",
            ],
        ))

    # CPU violations
    if analysis.cpu.total_violations >= THRESHOLDS["cpu_violations_high"]:
        offenders = ", ".join(name for name, _ in analysis.cpu.top_offenders[:5])
        recs.append(Recommendation(
            title="Apps exceeding CPU limits",
            severity=Severity.HIGH,
            description=(
                f"{analysis.cpu.total_violations} CPU resource violations. "
                f"Top offenders: {offenders}. "
                "This drains battery and causes thermal throttling."
            ),
            steps=[
                "Settings > General > Background App Refresh > Disable for heavy apps",
                "Check if any of these apps have pending updates",
                "Delete apps that consistently violate CPU limits",
            ],
        ))
    elif analysis.cpu.total_violations >= THRESHOLDS["cpu_violations_medium"]:
        recs.append(Recommendation(
            title="Some apps using excessive CPU",
            severity=Severity.MEDIUM,
            description=f"{analysis.cpu.total_violations} CPU violations detected.",
            steps=[
                "Settings > General > Background App Refresh > Review settings",
                "Update all apps via App Store",
            ],
        ))

    # Storage
    if storage.percent_used > THRESHOLDS["storage_high"]:
        recs.append(Recommendation(
            title="Storage almost full",
            severity=Severity.HIGH,
            description=(
                f"Storage is {storage.percent_used}% full "
                f"({storage.free_gb} GB free). Low storage degrades performance."
            ),
            steps=[
                "Settings > General > iPhone Storage > Review and delete large apps",
                "Delete old photos/videos or enable iCloud Photos",
                "Clear Safari cache: Settings > Apps > Safari > Clear History",
            ],
        ))

    # High crash rate
    if analysis.frequency.date_range_days > 0:
        daily_avg = analysis.frequency.total_crashes / max(analysis.frequency.date_range_days, 1)
        if daily_avg >= THRESHOLDS["crash_rate_critical"]:
            recs.append(Recommendation(
                title="Abnormally high crash rate",
                severity=Severity.CRITICAL,
                description=(
                    f"Averaging {daily_avg:.0f} crashes/day over "
                    f"{analysis.frequency.date_range_days} days."
                ),
                steps=[
                    "Check for iOS update: Settings > General > Software Update",
                    "If on latest iOS: Settings > General > Reset > Reset All Settings",
                    "As last resort: backup and restore the iPhone via Finder/iTunes",
                ],
            ))

    # Safari crashes
    safari_count = 0
    for name, count in analysis.frequency.top_crashing_apps:
        if "safari" in name.lower() or "MobileSafari" in name or "WebKit" in name:
            safari_count += count
    if safari_count > 20:
        recs.append(Recommendation(
            title="Safari instability",
            severity=Severity.MEDIUM,
            description=f"Safari/WebKit crashed {safari_count} times.",
            steps=[
                "Settings > Apps > Safari > Clear History and Website Data",
                "Disable Safari extensions if any are installed",
                "Check for iOS update",
            ],
        ))

    # Sort by severity
    severity_order = {
        Severity.CRITICAL: 0,
        Severity.HIGH: 1,
        Severity.MEDIUM: 2,
        Severity.LOW: 3,
        Severity.INFO: 4,
    }
    recs.sort(key=lambda r: severity_order.get(r.severity, 99))

    return recs
