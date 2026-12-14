"""Pure prayer-time logic, independent of Qt so it can be tested directly.

Diyanet delivers six times per day in this order:
Fajr (Imsak), Shurūq (sunrise), Dhuhr, Asr, Maghrib, Isha.
Shurūq is shown but is not a prayer: no Adhan is played for it, and the
Fajr time ends with it.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

FAJR, SHURUQ, DHUHR, ASR, MAGHRIB, ISHA = range(6)
ACTUAL_PRAYER_INDICES = (FAJR, DHUHR, ASR, MAGHRIB, ISHA)

# The clock ticks once per second. A generous window makes sure a delayed
# tick (busy Raspberry Pi, modal dialog, suspended display) never swallows an
# Adhan. Each prayer is still played at most once thanks to its date/index key.
ADHAN_GRACE = timedelta(seconds=60)


def parse_hhmm(value):
    return datetime.strptime(value, "%H:%M").time()


@dataclass(frozen=True)
class PrayerState:
    active_index: object  # int or None (between sunrise and Dhuhr)
    next_index: int
    next_at: datetime
    previous_at: datetime
    next_is_tomorrow: bool

    def remaining_seconds(self, now):
        return max(0, int((self.next_at - now).total_seconds()))

    def progress(self, now):
        """Share of the time between the previous and the next prayer, 0..1."""
        span = (self.next_at - self.previous_at).total_seconds()
        if span <= 0:
            return 0.0
        return min(1.0, max(0.0, (now - self.previous_at).total_seconds() / span))


class PrayerDay:
    """Prayer times of one date plus the next day's Fajr, parsed once."""

    def __init__(self, day: date, today_times, tomorrow_times):
        if len(today_times) != 6 or len(tomorrow_times) != 6:
            raise ValueError("Six prayer times per day are required.")
        self.day = day
        self.times = [datetime.combine(day, parse_hhmm(value)) for value in today_times]
        self.tomorrow_fajr = datetime.combine(day + timedelta(days=1), parse_hhmm(tomorrow_times[FAJR]))
        self.previous_isha = self.times[ISHA] - timedelta(days=1)

    @classmethod
    def from_data(cls, data):
        day = datetime.strptime(data["requestSuccess"][1], "%d.%m.%Y").date()
        return cls(day, data["Prayers"], data["nextDayPrayers"]["prayers"])

    def state_at(self, now: datetime) -> PrayerState:
        passed = [index for index in ACTUAL_PRAYER_INDICES if self.times[index] <= now]
        upcoming = [index for index in ACTUAL_PRAYER_INDICES if self.times[index] > now]

        if upcoming:
            next_index, next_at, next_is_tomorrow = upcoming[0], self.times[upcoming[0]], False
        else:
            next_index, next_at, next_is_tomorrow = FAJR, self.tomorrow_fajr, True

        if passed:
            active_index = passed[-1]
            previous_at = self.times[active_index]
        else:
            # Before today's Fajr, yesterday's Isha is still running.
            active_index = ISHA
            previous_at = self.previous_isha

        if active_index == FAJR and now >= self.times[SHURUQ]:
            active_index = None  # Fajr ends at sunrise.

        return PrayerState(active_index, next_index, next_at, previous_at, next_is_tomorrow)

    def due_adhan(self, now: datetime, last_key=None):
        """Return (key, index) of a prayer whose Adhan is due now, else None."""
        for index in ACTUAL_PRAYER_INDICES:
            elapsed = now - self.times[index]
            key = (self.day, index)
            if timedelta(0) <= elapsed < ADHAN_GRACE and key != last_key:
                return key, index
        return None

    def islamic_midnight(self) -> time:
        """Midpoint between Maghrib and the next Fajr."""
        maghrib = self.times[MAGHRIB]
        return (maghrib + (self.tomorrow_fajr - maghrib) / 2).time()


def format_duration(seconds):
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"
