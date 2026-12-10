
"""
Foodie's Restaurant Website
Reservation Service
"""

from datetime import datetime, date, time, timedelta
from datetime import timezone


# Restaurant configuration
RESTAURANT_TIMEZONE = timezone(
    timedelta(hours=5, minutes=30)
)

OPENING_TIME = time(10, 0)
CLOSING_TIME = time(22, 0)

MAX_GUESTS = 10
MAX_ADVANCE_DAYS = 30
BOOKING_DURATION = 90


# Allowed reservation status transitions
STATUS_TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set()
}


# 1. Validate reservation date
def validate_date(reservation_date):

    if not isinstance(reservation_date, str):
        raise ValueError("Invalid reservation date.")

    try:
        booking_date = date.fromisoformat(
            reservation_date
        )

    except ValueError:
        raise ValueError(
            "Date must be in YYYY-MM-DD format."
        )

    today = datetime.now(
        RESTAURANT_TIMEZONE
    ).date()

    if booking_date < today:
        raise ValueError(
            "Reservation date cannot be in the past."
        )

    if booking_date > today + timedelta(
        days=MAX_ADVANCE_DAYS
    ):
        raise ValueError(
            "Reservations can only be made "
            "30 days in advance."
        )

    return booking_date.isoformat()


# 2. Validate reservation time
def validate_time(reservation_time):

    if not isinstance(reservation_time, str):
        raise ValueError("Invalid reservation time.")

    try:
        booking_time = datetime.strptime(
            reservation_time,
            "%H:%M"
        ).time()

    except ValueError:
        raise ValueError(
            "Time must be in HH:MM format."
        )

    latest_booking = (
        datetime.combine(
            date.today(),
            CLOSING_TIME
        ) - timedelta(minutes=BOOKING_DURATION)
    ).time()

    if not OPENING_TIME <= booking_time <= latest_booking:
        raise ValueError(
            "Reservation time must be between "
            "10:00 and 20:30."
        )

    return booking_time.strftime("%H:%M")


# 3. Validate number of guests
def validate_guests(guests):

    if type(guests) is not int:
        raise ValueError(
            "Number of guests must be an integer."
        )

    if guests <= 0:
        raise ValueError(
            "At least one guest is required."
        )

    if guests > MAX_GUESTS:
        raise ValueError(
            f"Maximum guests allowed is {MAX_GUESTS}."
        )

    return guests


# 4. Validate complete reservation
def validate_reservation(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid reservation data.")

    required_fields = {
        "reservation_date",
        "reservation_time",
        "guests"
    }

    if not required_fields.issubset(data):
        raise ValueError(
            "Date, time and guests are required."
        )

    booking_date = validate_date(
        data["reservation_date"]
    )

    booking_time = validate_time(
        data["reservation_time"]
    )

    guests = validate_guests(
        data["guests"]
    )

    booking_datetime = datetime.fromisoformat(
        f"{booking_date}T{booking_time}"
    ).replace(tzinfo=RESTAURANT_TIMEZONE)

    if booking_datetime <= datetime.now(
        RESTAURANT_TIMEZONE
    ):
        raise ValueError(
            "Reservation must be in the future."
        )

    special_request = data.get(
        "special_request", ""
    )

    if not isinstance(special_request, str):
        raise ValueError(
            "Special request must be a string."
        )

    if len(special_request) > 500:
        raise ValueError(
            "Special request is too long."
        )

    return {
        "reservation_date": booking_date,
        "reservation_time": booking_time,
        "guests": guests,
        "special_request": special_request.strip()
    }


# 5. Check table availability
def check_availability(data, reservation_model):

    validated = validate_reservation(data)

    return reservation_model.check_availability(
        validated["reservation_date"],
        validated["reservation_time"],
        validated["guests"],
        BOOKING_DURATION
    )


# 6. Create a new reservation
def create_reservation(
    user_id,
    data,
    reservation_model
):

    if not user_id:
        raise ValueError("User ID is required.")

    validated = validate_reservation(data)

    reservation_data = {
        "user_id": user_id,
        **validated,
        "duration_minutes": BOOKING_DURATION,
        "status": "pending"
    }

    # The model must check availability and
    # create the reservation atomically.
    reservation = (
        reservation_model.create_if_available(
            reservation_data
        )
    )

    if not reservation:
        raise ValueError(
            "No table available for the selected time."
        )

    return {
        "success": True,
        "message": "Reservation request created.",
        "reservation": reservation
    }


# 7. Retrieve customer reservations
def get_reservations(user_id, reservation_model):

    if not user_id:
        raise ValueError("User ID is required.")

    return reservation_model.get_reservations_by_user(
        user_id
    )


# 8. Retrieve a particular reservation
def get_reservation_by_id(
    reservation_id,
    user_id,
    reservation_model
):

    reservation = (
        reservation_model.get_reservation_by_id(
            reservation_id
        )
    )

    if (
        not reservation
        or reservation["user_id"] != user_id
    ):
        raise ValueError("Reservation not found.")

    return reservation


# 9. Cancel customer reservation
def cancel_reservation(
    reservation_id,
    user_id,
    reservation_model
):

    reservation = get_reservation_by_id(
        reservation_id,
        user_id,
        reservation_model
    )

    if reservation["status"] not in {
        "pending", "confirmed"
    }:
        raise ValueError(
            "This reservation cannot be cancelled."
        )

    return reservation_model.update_status(
        reservation_id,
        "cancelled",
        expected_status=reservation["status"]
    )


# 10. Update reservation status
# Only authorized administrators should
# be allowed to call this function.
def update_reservation_status(
    reservation_id,
    new_status,
    reservation_model
):

    reservation = (
        reservation_model.get_reservation_by_id(
            reservation_id
        )
    )

    if not reservation:
        raise ValueError("Reservation not found.")

    current_status = reservation["status"]

    allowed_statuses = STATUS_TRANSITIONS.get(
        current_status,
        set()
    )

    if new_status not in allowed_statuses:
        raise ValueError(
            "Invalid reservation status transition."
        )

    return reservation_model.update_status(
        reservation_id,
        new_status,
        expected_status=current_status
    )
