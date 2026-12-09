from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

import database
import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Every test gets its own empty database, so tests never affect each other."""
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "test.db"))
    database.create_table()
    return TestClient(main.app)


def next_day(weekday):
    """Find the next date that falls on a weekday. Monday = 0 ... Sunday = 6."""
    day = main.today_in_johannesburg() + timedelta(days=1)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return str(day)


def sample_booking(**changes):
    booking = {
        "name": "Thandi Nkosi",
        "phone": "082 123 4567",
        "grade": "8-11",
        "subject": "Mathematics",
        "lesson_type": "Online",
        "date": next_day(0),  # next Monday
        "time": "15:00",
        "notes": "Fractions test",
    }
    booking.update(changes)
    return booking


def test_home_says_hello(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Hello" in response.json()["message"]


def test_book_a_lesson(client):
    response = client.post("/bookings", json=sample_booking())
    assert response.status_code == 201
    assert response.json()["name"] == "Thandi Nkosi"
    assert len(client.get("/bookings").json()) == 1


def test_double_booking_is_refused(client):
    client.post("/bookings", json=sample_booking())
    response = client.post("/bookings", json=sample_booking(name="Sipho Dlamini"))
    assert response.status_code == 409


def test_slots_show_the_taken_time(client):
    booking = sample_booking()
    client.post("/bookings", json=booking)
    slots = client.get("/slots", params={"date": booking["date"]}).json()["slots"]
    taken = [slot for slot in slots if slot["time"] == "15:00"][0]
    assert taken["free"] is False


def test_sunday_is_refused(client):
    response = client.post("/bookings", json=sample_booking(date=next_day(6)))
    assert response.status_code == 422


def test_past_date_is_refused(client):
    yesterday = str(main.today_in_johannesburg() - timedelta(days=1))
    response = client.post("/bookings", json=sample_booking(date=yesterday))
    assert response.status_code == 422


def test_bad_phone_is_refused(client):
    response = client.post("/bookings", json=sample_booking(phone="123"))
    assert response.status_code == 422


def test_saturday_has_morning_times_only(client):
    saturday = next_day(5)
    assert client.post("/bookings", json=sample_booking(date=saturday, time="09:00")).status_code == 201
    assert client.post("/bookings", json=sample_booking(date=saturday, time="14:00")).status_code == 422


def test_cancel_a_booking(client):
    booking_id = client.post("/bookings", json=sample_booking()).json()["id"]
    assert client.delete(f"/bookings/{booking_id}").status_code == 204
    assert client.get("/bookings").json() == []
    assert client.delete(f"/bookings/{booking_id}").status_code == 404

 
def test_our_website_is_allowed_to_call_the_api(client):
    response = client.options(
        "/bookings",
        headers={
            "Origin": "https://phindigee628-creator.github.io",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers["access-control-allow-origin"] == "https://phindigee628-creator.github.io"