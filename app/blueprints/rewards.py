from flask import Blueprint, flash, redirect, render_template, session, url_for

from ..auth_utils import role_required
from ..db import get_db_connection

bp = Blueprint("rewards", __name__, url_prefix="/rewards")


@bp.route("/")
@role_required("renter")
def view():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT Points FROM RewardProgram WHERE Email = %s", (email,))
            points = cur.fetchone()
            if not points:
                flash("You are not enrolled in the reward program.")
                return redirect(url_for("main.home"))
    return render_template("rewards/view.html", points=points)


@bp.route("/history")
@role_required("renter")
def history():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM RewardProgram WHERE Email = %s", (email,))
            if not cur.fetchone():
                flash("You are not enrolled in the reward program.")
                return redirect(url_for("main.home"))
            cur.execute("SELECT Points FROM RewardProgram WHERE Email = %s", (email,))
            total_points = cur.fetchone()[0]
            cur.execute(
                """
                WITH BookingGroups AS (
                    SELECT
                        MIN(b.Booking_ID) as Booking_ID,
                        MIN(b.Booking_Date) as Booking_Date,
                        b.Property_ID,
                        b.Renter_Email,
                        COUNT(*) as Duration
                    FROM Booking b
                    WHERE b.Renter_Email = %s
                    GROUP BY b.Property_ID, b.Renter_Email, b.Booking_Date::date
                )
                SELECT
                    bg.Booking_ID,
                    bg.Booking_Date,
                    p.Property_ID,
                    p.Street,
                    p.City,
                    p.State,
                    p.Zip,
                    p.Price,
                    (bg.Duration * p.Price) as Points_Earned,
                    bg.Duration
                FROM BookingGroups bg
                JOIN Property p ON bg.Property_ID = p.Property_ID
                ORDER BY bg.Booking_Date DESC
                """,
                (email,),
            )
            bookings = cur.fetchall()
    return render_template("rewards/history.html", bookings=bookings, total_points=total_points)
