from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from psycopg2 import errors

from ..auth_utils import role_required
from ..db import get_db_connection
from ..validators import is_valid_card, is_valid_cvv

bp = Blueprint("cards", __name__, url_prefix="/cards")


@bp.route("/")
@role_required("renter")
def list_cards():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.Card_Number, c.CVV, c.Expiry_Date, c.Billing_Address,
                       a.Street, a.City, a.State, a.Zip
                FROM CreditCard c
                LEFT JOIN Address a ON c.Billing_Address = a.AddressID AND c.Renter_Email = a.Email
                WHERE c.Renter_Email = %s
                """,
                (email,),
            )
            cards = cur.fetchall()
    return render_template("cards/list.html", cards=cards)


@bp.route("/add", methods=["GET", "POST"])
@role_required("renter")
def add():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT AddressID, Street, City, State, Zip FROM Address WHERE Email = %s",
                (email,),
            )
            addresses = cur.fetchall()

    if request.method == "POST":
        card_number = request.form["card_number"]
        cvv = request.form["cvv"]
        expiry_month = request.form["expiry_month"]
        expiry_year = request.form["expiry_year"]
        billing_address = request.form["billing_address"]

        if not is_valid_card(card_number):
            flash("Card number must be 16 digits.")
            return redirect(url_for("cards.add"))
        if not is_valid_cvv(cvv):
            flash("CVV must be 3 digits.")
            return redirect(url_for("cards.add"))
        try:
            expiry_date = datetime(int(expiry_year), int(expiry_month), 1)
            if expiry_date <= datetime.now():
                flash("Card has expired.")
                return redirect(url_for("cards.add"))
        except ValueError:
            flash("Invalid expiry date.")
            return redirect(url_for("cards.add"))

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM Address WHERE Email = %s AND AddressID = %s", (email, billing_address))
                if not cur.fetchone():
                    flash("Billing address does not exist or does not belong to you.")
                    return redirect(url_for("cards.add"))
                cur.execute(
                    "SELECT 1 FROM CreditCard WHERE Renter_Email = %s AND Card_Number = %s",
                    (email, card_number),
                )
                if cur.fetchone():
                    flash("This card is already registered.")
                    return redirect(url_for("cards.add"))
                try:
                    cur.execute(
                        """
                        INSERT INTO CreditCard (Card_Number, CVV, Expiry_Date, Renter_Email, Billing_Address)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (card_number, cvv, expiry_date, email, billing_address),
                    )
                    conn.commit()
                except errors.UniqueViolation:
                    conn.rollback()
                    flash("This card number is already in use.")
                    return redirect(url_for("cards.add"))
        flash("Credit card added!")
        return redirect(url_for("cards.list_cards"))
    return render_template("cards/add.html", addresses=addresses)


@bp.route("/edit/<card_number>", methods=["GET", "POST"])
@role_required("renter")
def edit(card_number):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT CVV, Expiry_Date, Billing_Address FROM CreditCard WHERE Renter_Email = %s AND Card_Number = %s",
                (email, card_number),
            )
            card = cur.fetchone()
            if not card:
                abort(404)
            cur.execute(
                "SELECT AddressID, Street, City, State, Zip FROM Address WHERE Email = %s",
                (email,),
            )
            addresses = cur.fetchall()

    if request.method == "POST":
        cvv = request.form["cvv"]
        expiry_month = request.form["expiry_month"]
        expiry_year = request.form["expiry_year"]
        billing_address = request.form["billing_address"]
        if not is_valid_cvv(cvv):
            flash("CVV must be 3 digits.")
            return redirect(url_for("cards.edit", card_number=card_number))
        try:
            expiry_date = datetime(int(expiry_year), int(expiry_month), 1)
            if expiry_date <= datetime.now():
                flash("Card has expired.")
                return redirect(url_for("cards.edit", card_number=card_number))
        except ValueError:
            flash("Invalid expiry date.")
            return redirect(url_for("cards.edit", card_number=card_number))
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE CreditCard SET CVV=%s, Expiry_Date=%s, Billing_Address=%s WHERE Renter_Email=%s AND Card_Number=%s",
                    (cvv, expiry_date, billing_address, email, card_number),
                )
                conn.commit()
        flash("Credit card updated!")
        return redirect(url_for("cards.list_cards"))
    return render_template("cards/edit.html", card=card, card_number=card_number, addresses=addresses)


@bp.route("/delete/<card_number>")
@role_required("renter")
def delete(card_number):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM Booking WHERE Renter_Email = %s AND Card_Number = %s",
                (email, card_number),
            )
            if cur.fetchone():
                flash("Cannot delete: Card is used in a booking.")
                return redirect(url_for("cards.list_cards"))
            cur.execute(
                "DELETE FROM CreditCard WHERE Renter_Email = %s AND Card_Number = %s",
                (email, card_number),
            )
            conn.commit()
    flash("Credit card deleted!")
    return redirect(url_for("cards.list_cards"))
