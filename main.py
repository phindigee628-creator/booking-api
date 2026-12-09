import re
import sqlite3
from datetime import date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import (
    add_booking,
    create_table,
    delete_booking,
    get_all_bookings,
    get_taken_times,
)

app = FastAPI(title="BrightPath Booking API")
create_table()

# Let our website (on GitHub Pages) talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://phindigee628-creator.github.io"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

# ---------- The rules (same as the website) ----------
WEEKDAY_SLOTS = ["14:00", "15:00", "16:00", "17:00"]
SATURDAY_SLOTS = ["09:00", "10:00", "11:00", "12:00"]
DAYS_AHEAD = 60
SUBJECTS = [
    "Mathematics",
    "Mathematical Literacy",
    "Physical Sciences",
    "Life Sciences",
    "English",
    "Afrikaans",
    "Accounting",
    "Business Studies",
    "Computer Applications Technology",
]


class BookingIn(BaseModel):
    """What the website sends us when someone books a lesson."""

    name: str = Field(min_length=2, max_length=60)
    phone: str
    grade: Literal["4-7", "8-11", "12"]
    subject: str
    lesson_type: Literal["Online", "At home"]
    date: str  # looks like 2026-12-14
    time: str  # looks like 15:00
    notes: str = Field(default="", max_length=300)


def today_in_johannesburg():
    return datetime.now(ZoneInfo("Africa/Johannesburg")).date()


def read_date(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise HTTPException(status_code=422, detail="Date must look like 2026-12-14.")


def get_slots(day):
    weekday = day.weekday()  # Monday = 0 ... Sunday = 6
    if weekday == 6:
        return []
    if weekday == 5:
        return SATURDAY_SLOTS
    return WEEKDAY_SLOTS


def check_day(day):
    """Stop the request if the day is not allowed."""
    today = today_in_johannesburg()
    if day < today:
        raise HTTPException(status_code=422, detail="Please choose today or a day in the future.")
    if day > today + timedelta(days=DAYS_AHEAD):
        raise HTTPException(status_code=422, detail=f"Please choose a date within the next {DAYS_AHEAD} days.")
    if not get_slots(day):
        raise HTTPException(status_code=422, detail="We are closed on Sundays.")


def is_valid_phone(text):
    cleaned = re.sub(r"[\s-]", "", text)
    return re.fullmatch(r"(\+27|0)[1-9]\d{8}", cleaned) is not None


# ---------- The 4 actions ----------
@app.get("/")
def home():
    return {"message": "Hello from the BrightPath Booking API"}


@app.get("/slots")
def free_slots(date: str):
    day = read_date(date)
    check_day(day)
    taken = get_taken_times(date)
    return {
        "date": date,
        "slots": [{"time": slot, "free": slot not in taken} for slot in get_slots(day)],
    }


@app.post("/bookings", status_code=201)
def create_booking(booking: BookingIn):
    day = read_date(booking.date)
    check_day(day)

    if not is_valid_phone(booking.phone):
        raise HTTPException(status_code=422, detail="Enter a valid cell number, like 082 123 4567.")
    if booking.subject not in SUBJECTS:
        raise HTTPException(status_code=422, detail="Please choose a subject from the list.")
    if booking.time not in get_slots(day):
        raise HTTPException(status_code=422, detail="That time is not available on this day.")

    try:
        new_id = add_booking(
            booking.name.strip(),
            booking.phone.strip(),
            booking.grade,
            booking.subject,
            booking.lesson_type,
            booking.date,
            booking.time,
            booking.notes.strip(),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="That time is already booked. Please choose another.")

    return {"id": new_id, **booking.model_dump()}


@app.get("/bookings")
def list_bookings():
    return get_all_bookings()


@app.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(booking_id: int):
    if not delete_booking(booking_id):
        raise HTTPException(status_code=404, detail="Booking not found.")
    return Response(status_code=204)
