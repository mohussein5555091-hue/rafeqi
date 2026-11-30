"""body_measurements: waist, hips, chest, arm and thigh added from the Progress tab between check-ins (2026-11-30).
Phones are the only device people use, and the check-in comes once a week; this lets a measurement go in any day."""

import datetime as dt

from app.measurements import latest_measurements
from app.models import CheckIn, Profile
from app.plans import latest_waist


def test_add_measurements_then_correct_the_same_day(make_user):
    u = make_user()
    first = u.client.post("/api/measurements", json={"waistCm": 92.5, "armCm": 34})
    assert first.status_code == 200, first.text
    assert first.json() | {"id": "x"} == {"id": "x", "date": "2026-09-28", "waistCm": 92.5, "armCm": 34,
                                          "hipsCm": None, "chestCm": None, "thighCm": None}
    again = u.client.post("/api/measurements", json={"waistCm": 92})
    assert again.json()["id"] == first.json()["id"]  # same day → same row; what's sent replaces it
    assert [(m["waistCm"], m["armCm"]) for m in u.client.get("/api/measurements").json()] == [(92, None)]


def test_measurement_input_rules(make_user):
    u = make_user()
    post = lambda body: u.client.post("/api/measurements", json=body).status_code  # noqa: E731
    assert post({}) == 422                                       # at least one measurement
    assert post({"waistCm": 30}) == 422                          # the check-in's ranges (checkin_questions.yaml)
    assert post({"armCm": 80}) == 422
    assert post({"waistCm": 90, "date": "2026-10-05"}) == 422    # future
    assert post({"waistCm": 90, "date": "2026-09-20"}) == 200    # back-fill


def test_list_in_date_order_and_delete(make_user):
    u = make_user()
    for day, w in [("2026-09-27", 91), ("2026-09-25", 93)]:
        u.client.post("/api/measurements", json={"waistCm": w, "date": day})
    rows = u.client.get("/api/measurements").json()
    assert [m["date"] for m in rows] == ["2026-09-25", "2026-09-27"]
    assert u.client.delete(f"/api/measurements/{rows[0]['id']}").status_code == 204
    assert u.client.delete(f"/api/measurements/{rows[0]['id']}").status_code == 404
    assert [m["date"] for m in u.client.get("/api/measurements").json()] == ["2026-09-27"]


def _checkin(db, user_id: str, submitted: dt.date, **cm) -> CheckIn:
    ci = CheckIn(user_id=user_id, week_number=1, week_start=submitted - dt.timedelta(days=5), status="submitted",
                 submitted_at=dt.datetime.combine(submitted, dt.time(9), tzinfo=dt.UTC), weight_kg=88,
                 **{f"{k}_cm": v for k, v in cm.items()})
    db.add(ci)
    db.commit()
    return ci


def test_progress_mixes_checkin_and_added_measurements_by_date(make_user, db):
    u = make_user()
    _checkin(db, u.id, dt.date(2026, 9, 24), waist=95)
    u.client.post("/api/measurements", json={"waistCm": 94, "date": "2026-09-22"})
    u.client.post("/api/measurements", json={"waistCm": 93, "hipsCm": 101, "date": "2026-09-26"})
    m = u.client.get("/api/progress").json()["measurements"]
    assert [(x["date"], x["source"], x["waist"]) for x in m] == [
        ("2026-09-22", "manual", 94), ("2026-09-24", "checkin", 95), ("2026-09-26", "manual", 93)]
    assert m[2]["hips"] == 101 and "hips" not in m[1]  # only what was measured
    assert all(x["id"] for x in m)


def test_the_newest_measurement_wins_for_the_plan_and_the_next_checkin(make_user, db):
    u = make_user()
    profile = db.get(Profile, u.id) or Profile(user_id=u.id)
    profile.waist_cm = 99
    _checkin(db, u.id, dt.date(2026, 9, 24), waist=95, hips=103)
    assert latest_waist(db, u.id, profile) == 95
    u.client.post("/api/measurements", json={"waistCm": 93, "date": "2026-09-26"})
    db.expire_all()
    assert latest_waist(db, u.id, profile) == 93          # added after the check-in: it's the newest
    assert latest_measurements(db, u.id) == {"waist": 93, "hips": 103}  # each one's newest value
    u.client.post("/api/measurements", json={"waistCm": 96, "date": "2026-09-20"})
    db.expire_all()
    assert latest_waist(db, u.id, profile) == 93          # an older back-fill doesn't win
