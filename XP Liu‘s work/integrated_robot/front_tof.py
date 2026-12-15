"""Qualify front VL53L4CD samples and remember which sensor saw an obstacle."""

MIN_SIGNAL_KCPS = 3000
MAX_SIGMA_MM = 10
MIN_SIGNAL_AMBIENT_RATIO = 25
MAX_AGE_MS = 250
OBSTACLE_MM = 150
BACKUP_PERCENT = 45
QUALITY_FIELDS = ("signal_kcps", "ambient_kcps", "sigma_mm")


def sensor_pair(records):
    return tuple(records[i] if isinstance(records, list) and i < len(records) else None for i in (0, 1))


def has_quality_fields(sample):
    return isinstance(sample, dict) and all(key in sample for key in QUALITY_FIELDS)


def qualified_range(sample, packet_age_s, *, min_ratio=MIN_SIGNAL_AMBIENT_RATIO):
    """Return (millimeters, display text). Only a fresh, qualified measurement has a distance."""
    if not isinstance(sample, dict):
        return None, "unavailable"
    if sample.get("state") != "valid":
        return None, str(sample.get("state") or "unavailable")
    mm, age = sample.get("mm"), sample.get("age_ms")
    if type(age) is not int or not 0 <= age <= MAX_AGE_MS or not 0 <= packet_age_s <= (MAX_AGE_MS - age) / 1000:
        return None, "stale"
    if type(mm) is not int or not 1 <= mm <= 1200:
        return None, "invalid range"
    if not has_quality_fields(sample):
        return None, f"{mm} mm (unverified)"
    if type(sample.get("status")) is not int or sample["status"] != 0:
        return None, "invalid status"
    signal, ambient, sigma = (sample[key] for key in QUALITY_FIELDS)
    if (type(signal) is not int or type(ambient) is not int or type(sigma) not in (int, float) or
            not 0 <= signal <= 65535 * 8 or not 0 <= ambient <= 65535 * 8):
        return None, "invalid quality"
    if signal < MIN_SIGNAL_KCPS:
        return None, "weak signal"
    if not 0 <= sigma <= MAX_SIGMA_MM:
        return None, "invalid sigma"
    if signal < min_ratio * ambient:
        return None, "high ambient"
    return mm, f"{mm} mm"


def rear_surface_ranges(records, packet_age_s, readings, expected_m, aligned):
    """Corroborate a low-ratio channel only on the optically aligned, measured rear target."""
    if not aligned or None not in readings or all(v is None for v in readings):
        return readings, False
    samples = sensor_pair(records)
    pair = [qualified_range(s,packet_age_s,min_ratio=15.5)[0] for s in samples]
    if (all(v is not None and 120 <= v <= 232 for v in pair)
            and abs(pair[0]-pair[1]) <= 8
            and all(s["signal_kcps"] >= 8500 and s["sigma_mm"] <= 2 for s in samples)
            and all(abs(v/1000-predicted)<.04 for v,predicted in zip(pair,expected_m))):
        return pair, True
    return readings, False


class FrontClearance:
    def __init__(self):
        self.blocked_sides = set()

    def update(self, records, packet_age_s):
        previously_blocked = bool(self.blocked_sides)
        close = False
        for side, sample in enumerate(sensor_pair(records)):
            mm, _ = qualified_range(sample, packet_age_s)
            if mm is None:
                continue
            if mm <= OBSTACLE_MM:
                self.blocked_sides.add(side)
                close = True
            else:
                self.blocked_sides.discard(side)
        if close:
            return "TOF_BACKUP"
        if self.blocked_sides:
            return "TOF_WAIT_CLEAR"
        if previously_blocked:
            return "TOF_CLEAR"
        return None
