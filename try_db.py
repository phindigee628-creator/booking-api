import os

from database import create_table, add_booking, get_all_bookings

# start fresh every time we test
if os.path.exists("bookings.db"):
    os.remove("bookings.db")

create_table()
new_id = add_booking("Thandi Nkosi", "0821234567", "8-11", "Mathematics", "Online", "2026-12-14", "15:00", "Fractions test")
print("Saved booking number", new_id)

for booking in get_all_bookings():
    print(booking)

# Try the same time again: it should be refused
try:
    add_booking("Sipho", "0831234567", "12", "English", "Online", "2026-12-14", "15:00")
except Exception as error:
    print("Refused:", error)