"""Constants, known process names, thresholds, and device mappings."""

from __future__ import annotations

# Apple Intelligence / on-device ML processes
APPLE_INTELLIGENCE_PROCESSES: set[str] = {
    "intelligenceplatformd",
    "IntelligencePlatformComposeService",
    "knowledgeconstructiond",
    "SiriInference",
    "slosd",
    "semanticimageslookupd",
    "triald",
    "knowledge-agent",
    "SiriSearchFeedback",
    "TGOnDeviceInferenceProviderServi",
    "TGOnDeviceInferenceProviderService",
    "suggestd",
    "duetexpertd",
    "CoreRoutineHelperService",
    "parsec",
    "parsecd",
    "PhotosSearchClientLighthouse",
}

# Jetsam reason code descriptions
JETSAM_REASONS: dict[str, str] = {
    "per-process-limit": "Process exceeded its memory limit",
    "vm-pageshortage": "System-wide memory pressure",
    "highwater": "Process exceeded its high-water memory mark",
    "fc-thrashing": "File cache thrashing detected",
    "vnode-limit": "System vnode limit reached",
}

WATCHDOG_CODE = "0x8badf00d"

THERMAL_PRESSURE_LEVELS: dict[str, int] = {
    "nominal": 0,
    "moderate": 1,
    "heavy": 2,
    "critical": 3,
    "sleeping": 4,
}

# iPhone model identifiers to human-readable names
MODEL_MAP: dict[str, str] = {
    "iPhone14,2": "iPhone 13 Pro",
    "iPhone14,3": "iPhone 13 Pro Max",
    "iPhone14,4": "iPhone 13 mini",
    "iPhone14,5": "iPhone 13",
    "iPhone14,7": "iPhone 14",
    "iPhone14,8": "iPhone 14 Plus",
    "iPhone15,2": "iPhone 14 Pro",
    "iPhone15,3": "iPhone 14 Pro Max",
    "iPhone15,4": "iPhone 15",
    "iPhone15,5": "iPhone 15 Plus",
    "iPhone16,1": "iPhone 15 Pro",
    "iPhone16,2": "iPhone 15 Pro Max",
    "iPhone17,1": "iPhone 16 Pro",
    "iPhone17,2": "iPhone 16 Pro Max",
    "iPhone17,3": "iPhone 16",
    "iPhone17,4": "iPhone 16 Plus",
    "iPhone17,5": "iPhone 16e",
}

# Severity thresholds for recommendations
THRESHOLDS = {
    "jetsam_critical": 50,
    "jetsam_high": 10,
    "cpu_violations_high": 10,
    "cpu_violations_medium": 3,
    "watchdog_high": 5,
    "watchdog_medium": 2,
    "battery_health_critical": 80,
    "battery_cycles_high": 500,
    "battery_cycles_medium": 300,
    "storage_high": 90,
    "storage_medium": 80,
    "crash_rate_critical": 20,
    "crash_rate_high": 10,
}
