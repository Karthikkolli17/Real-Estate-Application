from datetime import datetime, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_utils import role_required
from ..db import get_db_connection

bp = Blueprint("bookings", __name__)


@bp.route("/bookings")
def list_bookings():
    role = session.get("role")
    email = session.get("user")
    bookings = []
    if role not in ("renter", "agent"):
        abort(403)
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            if role == "renter":
                cur.execute(
                    """
                    SELECT b.Booking_ID, b.Property_ID, b.Booking_Date, b.Card_Number,
                           p.Street, p.City, p.State, p.Zip, p.Price, p.Type, p.Description
                    FROM Booking b
                    JOIN Property p ON b.Property_ID = p.Property_ID
                    WHERE b.Renter_Email = %s
                    """,
                    (email,),
                )
            else:
                cur.execute(
                    """
                    SELECT b.Booking_ID, b.Property_ID, b.Booking_Date, b.Card_Number, b.Renter_Email,
                           p.Street, p.City, p.State, p.Zip, p.Price, p.Type, p.Description
                    FROM Booking b
                    JOIN Property p ON b.Property_ID = p.Property_ID
                    WHERE p.agent_email = %s
                    """,
                    (email,),
                )
            bookings = cur.fetchall()
    return render_template("bookings/list.html", bookings=bookings)


@bp.route("/bookings/cancel/<int:booking_id>")
def cancel(booking_id):
    role = session.get("role")
    email = session.get("user")
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            if role == "renter":
                cur.execute(
                    "DELETE FROM Booking WHERE Booking_ID = %s AND Renter_Email = %s",
                    (booking_id, email),
                )
            elif role == "agent":
                cur.execute(
                    """
                    DELETE FROM Booking
                    WHERE Booking_ID = %s AND EXISTS (
                        SELECT 1 FROM Property p
                        WHERE p.Property_ID = Booking.Property_ID AND p.agent_email = %s
                    )
                    """,
                    (booking_id, email),
                )
            conn.commit()
    flash("Booking canceled!")
    return redirect(url_for("bookings.list_bookings"))


@bp.route("/book/<int:property_id>", methods=["GET", "POST"])
@role_required("renter")
def book_property(property_id):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT Card_Number FROM CreditCard WHERE Renter_Email = %s", (email,))
            cards = [c[0] for c in cur.fetchall()]
            cur.execute(
                """
                SELECT p.Street, p.City, p.State, p.Zip, p.Price, p.Type, p.Description,
                       n.Crime_Rate, n.Nearby_Schools
                FROM Property p
                LEFT JOIN Neighborhood n ON p.Neighborhood = n.Name
                WHERE p.Property_ID = %s
                """,
                (property_id,),
            )
            prop = cur.fetchall()

    if request.method == "POST":
        card = request.form["card"]
        start_date = request.form["start_date"]
        try:
            duration = int(request.form["duration"])
            start = datetime.strptime(start_date, "%Y-%m-%d")
            if duration < 1:
                flash("Duration must be at least 1 day.")
                return redirect(url_for("bookings.book_property", property_id=property_id))
        except ValueError:
            flash("Invalid date format. Use YYYY-MM-DD.")
            return redirect(url_for("bookings.book_property", property_id=property_id))

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                for i in range(duration):
                    check_date = start + timedelta(days=i)
                    cur.execute(
                        "SELECT 1 FROM Booking WHERE Property_ID = %s AND Booking_Date = %s",
                        (property_id, check_date),
                    )
                    if cur.fetchone():
                        flash("Property is not available for the selected dates.")
                        return redirect(url_for("bookings.book_property", property_id=property_id))

                price = float(prop[0][4])
                total_cost = price * duration

                for i in range(duration):
                    booking_date = start + timedelta(days=i)
                    cur.execute(
                        """
                        INSERT INTO Booking (Property_ID, Renter_Email, Booking_Date, Card_Number)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (property_id, email, booking_date, card),
                    )

                cur.execute("SELECT 1 FROM RewardProgram WHERE Email = %s", (email,))
                if cur.fetchone():
                    cur.execute(
                        "UPDATE RewardProgram SET Points = Points + %s WHERE Email = %s",
                        (int(total_cost), email),
                    )
                    flash(f"Booking successful! You earned {int(total_cost)} reward points.")
                else:
                    flash("Booking successful!")

                conn.commit()
        return redirect(url_for("bookings.list_bookings"))
    return render_template("bookings/book.html", cards=cards, prop=prop)
