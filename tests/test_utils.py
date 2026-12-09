import datetime
from zoneinfo import ZoneInfo

import pytest

from utils import outcome, parse_local_datetime, parse_score, record_line

MADRID = ZoneInfo("Europe/Madrid")


@pytest.mark.parametrize("text, expected", [("2-1", (2, 1)), ("0:3", (0, 3)), (" 1 - 1 ", (1, 1))])
def test_parse_score(text, expected):
    assert parse_score(text) == expected


@pytest.mark.parametrize("text", ["2", "a-b", "2-1-0", ""])
def test_parse_score_rejects_bad_input(text):
    with pytest.raises(ValueError):
        parse_score(text)


def test_parse_iso_date_converts_to_utc():
    result = parse_local_datetime("2026-12-24", "19:30", MADRID)
    assert result == datetime.datetime(2026, 12, 24, 18, 30, tzinfo=datetime.UTC)


def test_parse_summer_time():
    result = parse_local_datetime("2026-07-01", "20:00", MADRID)
    assert result.hour == 18


def test_parse_day_month_is_never_in_the_past():
    result = parse_local_datetime("01/01", "10:00", MADRID)
    assert result.date() >= datetime.datetime.now(MADRID).date() - datetime.timedelta(days=1)


@pytest.mark.parametrize("date, time", [("2026-13-01", "10:00"), ("tomorrow", "10:00"), ("2026-12-24", "25:00")])
def test_parse_datetime_rejects_bad_input(date, time):
    with pytest.raises(ValueError):
        parse_local_datetime(date, time, MADRID)


def test_outcome_and_record():
    assert outcome(2, 1) == "W"
    assert outcome(0, 2) == "L"
    assert outcome(1, 1) == "D"
    assert record_line([(2, 1), (0, 2), (3, 0), (1, 1)]) == "2W 1L 1D"
