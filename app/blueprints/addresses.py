from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_utils import role_required
from ..db import get_db_connection

bp = Blueprint("addresses", __name__, url_prefix="/addresses")


@bp.route("/")
@role_required("renter")
def list_addresses():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT AddressID, Street, City, State, Zip, Primary_Address FROM Address WHERE Email = %s",
                (email,),
            )
            addresses = cur.fetchall()
    return render_template("addresses/list.html", addresses=addresses)


@bp.route("/add", methods=["GET", "POST"])
@role_required("renter")
def add():
    if request.method == "POST":
        email = session["user"]
        street = request.form["street"]
        city = request.form["city"]
        state = request.form["state"]
        zip_code = request.form["zip"]
        primary = request.form.get("primary") == "on"
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                if primary:
                    cur.execute("UPDATE Address SET Primary_Address = FALSE WHERE Email = %s", (email,))
                cur.execute(
                    "INSERT INTO Address (Street, City, State, Zip, Email, Primary_Address) VALUES (%s, %s, %s, %s, %s, %s)",
                    (street, city, state, zip_code, email, primary),
                )
                conn.commit()
        flash("Address added!")
        return redirect(url_for("addresses.list_addresses"))
    return render_template("addresses/add.html")


@bp.route("/edit/<int:address_id>", methods=["GET", "POST"])
@role_required("renter")
def edit(address_id):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT Street, City, State, Zip, Primary_Address FROM Address WHERE Email = %s AND AddressID = %s",
                (email, address_id),
            )
            addr = cur.fetchone()
            if not addr:
                abort(404)
            if request.method == "POST":
                street = request.form["street"]
                city = request.form["city"]
                state = request.form["state"]
                zip_code = request.form["zip"]
                primary = request.form.get("primary") == "on"
                if primary:
                    cur.execute("UPDATE Address SET Primary_Address = FALSE WHERE Email = %s", (email,))
                cur.execute(
                    "UPDATE Address SET Street=%s, City=%s, State=%s, Zip=%s, Primary_Address=%s WHERE Email=%s AND AddressID=%s",
                    (street, city, state, zip_code, primary, email, address_id),
                )
                conn.commit()
                flash("Address updated!")
                return redirect(url_for("addresses.list_addresses"))
    return render_template("addresses/edit.html", addr=addr)


@bp.route("/delete/<int:address_id>")
@role_required("renter")
def delete(address_id):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM CreditCard WHERE Billing_Address = %s AND Renter_Email = %s",
                (address_id, email),
            )
            if cur.fetchone():
                flash("Cannot delete: Address is used as billing address for a credit card.")
                return redirect(url_for("addresses.list_addresses"))
            cur.execute(
                """
                SELECT 1 FROM Booking b
                JOIN Property p ON b.Property_ID = p.Property_ID
                WHERE p.Street = (SELECT Street FROM Address WHERE AddressID = %s)
                  AND p.City = (SELECT City FROM Address WHERE AddressID = %s)
                  AND p.State = (SELECT State FROM Address WHERE AddressID = %s)
                  AND p.Zip = (SELECT Zip FROM Address WHERE AddressID = %s)
                """,
                (address_id, address_id, address_id, address_id),
            )
            if cur.fetchone():
                flash("Cannot delete: Address is associated with an active booking.")
                return redirect(url_for("addresses.list_addresses"))
            cur.execute("DELETE FROM Address WHERE Email = %s AND AddressID = %s", (email, address_id))
            conn.commit()
    flash("Address deleted!")
    return redirect(url_for("addresses.list_addresses"))
