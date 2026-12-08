import sqlite3

DB_FILE = "bookings.db"


def get_connection():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row  # lets us read columns by name
    return connection


def create_table():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                grade TEXT NOT NULL,
                subject TEXT NOT NULL,
                lesson_type TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                notes TEXT,
                UNIQUE (date, time)
            )
            """
        )


def add_booking(name, phone, grade, subject, lesson_type, date, time, notes=""):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO bookings (name, phone, grade, subject, lesson_type, date, time, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (name, phone, grade, subject, lesson_type, date, time, notes),
        )
        return cursor.lastrowid


def get_all_bookings():
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM bookings ORDER BY date, time").fetchall()
        return [dict(row) for row in rows]

        

def get_taken_times(date):
    with get_connection() as connection:
        rows = connection.execute("SELECT time FROM bookings WHERE date = ?", (date,)).fetchall()
        return [row["time"] for row in rows]


def delete_booking(booking_id):
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        return cursor.rowcount > 0