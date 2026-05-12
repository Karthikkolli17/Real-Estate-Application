from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..auth_utils import role_required
from ..db import get_db_connection

bp = Blueprint("properties", __name__, url_prefix="/properties")


PROPERTY_SUBTYPE_TABLES = ("House", "Apartment", "Commercial_Building", "Land", "Vacation_Home")


def insert_subtype(cur, property_type, property_id, rooms, building_type, business_type, purpose):
    if property_type == "House":
        cur.execute("INSERT INTO House (Property_ID, Number_of_rooms) VALUES (%s, %s)", (property_id, rooms))
    elif property_type == "Apartment":
        cur.execute(
            "INSERT INTO Apartment (Property_ID, Number_of_rooms, Floor) VALUES (%s, %s, %s)",
            (property_id, rooms, building_type),
        )
    elif property_type == "Commercial Building":
        cur.execute(
            "INSERT INTO Commercial_Building (Property_ID, Business_Type) VALUES (%s, %s)",
            (property_id, business_type),
        )
    elif property_type == "Land":
        cur.execute(
            "INSERT INTO Land (Property_ID, Purpose_of_land) VALUES (%s, %s)",
            (property_id, purpose),
        )
    elif property_type == "Vacation Home":
        cur.execute(
            "INSERT INTO Vacation_Home (Property_ID, Number_of_rooms) VALUES (%s, %s)",
            (property_id, rooms),
        )


@bp.route("/")
@role_required("agent")
def list_properties():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.Property_ID, p.Street, p.City, p.State, p.Zip, p.Price, p.Availability,
                       p.Square_Footage, p.Description, p.Type, n.Name,
                       COALESCE(h.Number_of_rooms, a.Number_of_rooms, v.Number_of_rooms, NULL) as Bedrooms,
                       a.Floor, l.Purpose_of_land, c.Business_Type
                FROM Property p
                LEFT JOIN House h ON p.Property_ID = h.Property_ID
                LEFT JOIN Apartment a ON p.Property_ID = a.Property_ID
                LEFT JOIN Vacation_Home v ON p.Property_ID = v.Property_ID
                LEFT JOIN Land l ON p.Property_ID = l.Property_ID
                LEFT JOIN Commercial_Building c ON p.Property_ID = c.Property_ID
                LEFT JOIN Neighborhood n ON p.Neighborhood = n.Name
                WHERE p.Agent_Email = %s
                """,
                (email,),
            )
            properties = cur.fetchall()
    return render_template("properties/list.html", properties=properties)


@bp.route("/add", methods=["GET", "POST"])
@role_required("agent")
def add():
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT Name FROM Neighborhood")
            neighborhoods = cur.fetchall()

    if request.method == "POST":
        try:
            price = float(request.form["price"])
            square_footage = float(request.form["square_footage"])
            rooms = int(request.form["number_of_rooms"]) if request.form.get("number_of_rooms") else None
        except ValueError:
            flash("Invalid numeric values provided.")
            return redirect(url_for("properties.add"))

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO Property (Street, City, State, Zip, Price, Availability, Square_Footage,
                                          Description, Type, Agent_Email, Neighborhood)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING Property_ID
                    """,
                    (
                        request.form["street"], request.form["city"], request.form["state"],
                        request.form["zip"], price, "available" in request.form, square_footage,
                        request.form["description"], request.form["type"], email, request.form["neighborhood"],
                    ),
                )
                property_id = cur.fetchone()[0]
                insert_subtype(
                    cur,
                    request.form["type"],
                    property_id,
                    rooms,
                    request.form.get("building_type"),
                    request.form.get("business_type"),
                    request.form.get("purpose_of_land"),
                )
                conn.commit()
        flash("Property added!")
        return redirect(url_for("properties.list_properties"))
    return render_template("properties/add.html", neighborhoods=neighborhoods)


@bp.route("/edit/<int:property_id>", methods=["GET", "POST"])
@role_required("agent")
def edit(property_id):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.Street, p.City, p.State, p.Zip, p.Price, p.Availability, p.Square_Footage,
                       p.Description, p.Type, p.Neighborhood,
                       COALESCE(h.Number_of_rooms, a.Number_of_rooms, v.Number_of_rooms, NULL) as Bedrooms,
                       a.Floor, l.Purpose_of_land, c.Business_Type
                FROM Property p
                LEFT JOIN House h ON p.Property_ID = h.Property_ID
                LEFT JOIN Apartment a ON p.Property_ID = a.Property_ID
                LEFT JOIN Vacation_Home v ON p.Property_ID = v.Property_ID
                LEFT JOIN Land l ON p.Property_ID = l.Property_ID
                LEFT JOIN Commercial_Building c ON p.Property_ID = c.Property_ID
                WHERE p.Property_ID = %s AND p.Agent_Email = %s
                """,
                (property_id, email),
            )
            prop = cur.fetchone()
            if not prop:
                abort(404)
            cur.execute("SELECT Name FROM Neighborhood")
            neighborhoods = cur.fetchall()

    if request.method == "POST":
        try:
            price = float(request.form["price"])
            square_footage = float(request.form["square_footage"])
            rooms = int(request.form["number_of_rooms"]) if request.form.get("number_of_rooms") else None
        except ValueError:
            flash("Invalid numeric values provided.")
            return redirect(url_for("properties.edit", property_id=property_id))

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE Property
                    SET Street=%s, City=%s, State=%s, Zip=%s, Price=%s,
                        Availability=%s, Square_Footage=%s, Description=%s,
                        Type=%s, Neighborhood=%s
                    WHERE Property_ID=%s AND Agent_Email=%s
                    """,
                    (
                        request.form["street"], request.form["city"], request.form["state"],
                        request.form["zip"], price, "available" in request.form, square_footage,
                        request.form["description"], request.form["type"], request.form["neighborhood"],
                        property_id, email,
                    ),
                )
                for tbl in PROPERTY_SUBTYPE_TABLES:
                    cur.execute(f"DELETE FROM {tbl} WHERE Property_ID = %s", (property_id,))
                insert_subtype(
                    cur,
                    request.form["type"],
                    property_id,
                    rooms,
                    request.form.get("building_type"),
                    request.form.get("business_type"),
                    request.form.get("purpose_of_land"),
                )
                conn.commit()
        flash("Property updated!")
        return redirect(url_for("properties.list_properties"))
    return render_template("properties/edit.html", property=prop, neighborhoods=neighborhoods)


@bp.route("/delete/<int:property_id>")
@role_required("agent")
def delete(property_id):
    email = session["user"]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT Type FROM Property WHERE Property_ID = %s AND Agent_Email = %s", (property_id, email))
            row = cur.fetchone()
            if not row:
                flash("Property not found or you do not have permission to delete it.")
                return redirect(url_for("properties.list_properties"))
            cur.execute("SELECT 1 FROM Booking WHERE Property_ID = %s", (property_id,))
            if cur.fetchone():
                flash("Cannot delete: Property has bookings.")
                return redirect(url_for("properties.list_properties"))
            for tbl in PROPERTY_SUBTYPE_TABLES:
                cur.execute(f"DELETE FROM {tbl} WHERE Property_ID = %s", (property_id,))
            cur.execute("DELETE FROM Property WHERE Property_ID = %s", (property_id,))
            conn.commit()
    flash("Property deleted!")
    return redirect(url_for("properties.list_properties"))
