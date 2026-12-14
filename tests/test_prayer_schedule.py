from datetime import date, datetime, time

from HelperClasses.PrayerSchedule import (
    ASR, DHUHR, FAJR, ISHA, MAGHRIB, SHURUQ, PrayerDay, format_duration,
)

TODAY = ['04:48', '06:25', '13:07', '16:42', '19:39', '21:09']
TOMORROW = ['04:50', '06:27', '13:07', '16:40', '19:37', '21:07']
DAY = date(2026, 9, 7)


def at(hour, minute, second=0, day=DAY):
    return datetime.combine(day, time(hour, minute, second))


def prayer_day():
    return PrayerDay(DAY, TODAY, TOMORROW)


def test_fajr_is_active_only_until_sunrise():
    assert prayer_day().state_at(at(5, 0)).active_index == FAJR
    state = prayer_day().state_at(at(11, 42))
    assert state.active_index is None
    assert state.next_index == DHUHR
    assert state.remaining_seconds(at(11, 42)) == 85 * 60


def test_before_fajr_yesterdays_isha_is_active_and_fajr_is_next():
    state = prayer_day().state_at(at(3, 0))
    assert state.active_index == ISHA
    assert state.next_index == FAJR and not state.next_is_tomorrow


def test_after_isha_next_prayer_is_tomorrows_fajr():
    state = prayer_day().state_at(at(23, 0))
    assert state.active_index == ISHA
    assert state.next_is_tomorrow and state.next_at == at(4, 50, day=date(2026, 9, 8))


def test_progress_runs_from_previous_to_next_prayer():
    day = prayer_day()
    assert day.state_at(at(13, 7)).progress(at(13, 7)) == 0.0
    halfway = at(14, 54, 30)
    assert abs(day.state_at(halfway).progress(halfway) - 0.5) < 0.01


def test_adhan_survives_a_late_tick_but_plays_only_once():
    day = prayer_day()
    due = day.due_adhan(at(16, 42, 7))
    assert due == ((DAY, ASR), ASR)
    assert day.due_adhan(at(16, 42, 8), last_key=due[0]) is None
    assert day.due_adhan(at(16, 43, 30)) is None


def test_no_adhan_for_sunrise():
    assert prayer_day().due_adhan(at(6, 25, 1)) is None
    assert SHURUQ not in [prayer_day().due_adhan(at(h, m, 1))[1]
                          for h, m in ((4, 48), (13, 7), (16, 42), (19, 39), (21, 9))]


def test_islamic_midnight_uses_tomorrows_fajr():
    assert prayer_day().islamic_midnight() == time(0, 14, 30)
    assert MAGHRIB == 4


def test_format_duration():
    assert format_duration(3725) == '01:02:05'
