import datetime

from db import Database

NOW = datetime.datetime(2026, 12, 9, 20, 0, tzinfo=datetime.UTC)


def test_reminders_only_once_and_only_when_close():
    db = Database(":memory:")
    soon = db.add_scrim(1, "Team A", NOW + datetime.timedelta(minutes=20))
    db.add_scrim(1, "Team B", NOW + datetime.timedelta(hours=3))

    due = db.scrims_to_remind(NOW, 30)
    assert [s.id for s in due] == [soon]

    db.mark_reminded(soon)
    assert db.scrims_to_remind(NOW, 30) == []


def test_upcoming_skips_past_scrims():
    db = Database(":memory:")
    db.add_scrim(1, "Old", NOW - datetime.timedelta(days=1))
    db.add_scrim(1, "Later", NOW + datetime.timedelta(days=2))
    db.add_scrim(1, "Sooner", NOW + datetime.timedelta(days=1))
    assert [s.opponent for s in db.upcoming_scrims(NOW)] == ["Sooner", "Later"]


def test_results_filter_by_opponent_ignoring_case():
    db = Database(":memory:")
    db.add_result("Team A", 2, 1, NOW)
    db.add_result("team a", 0, 2, NOW + datetime.timedelta(days=1))
    db.add_result("Team B", 1, 1, NOW)

    results = db.results("TEAM A")
    assert [(r.our_score, r.their_score) for r in results] == [(0, 2), (2, 1)]
    assert len(db.results()) == 3
