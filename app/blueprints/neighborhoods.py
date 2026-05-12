from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth_utils import role_required
from ..db import get_db_connection

bp = Blueprint("neighborhoods", __name__, url_prefix="/neighborhoods")


@bp.route("/")
@role_required("agent")
def list_neighborhoods():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT Name, Crime_Rate, Nearby_Schools FROM Neighborhood")
            neighborhoods = cur.fetchall()
    return render_template("neighborhoods/list.html", neighborhoods=neighborhoods)


@bp.route("/add", methods=["GET", "POST"])
@role_required("agent")
def add():
    if request.method == "POST":
        name = request.form["name"]
        crime = request.form["crime"]
        schools = request.form["schools"]
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM Neighborhood WHERE Name = %s", (name,))
                if cur.fetchone():
                    flash("Neighborhood already exists.")
                    return redirect(url_for("neighborhoods.list_neighborhoods"))
                cur.execute(
                    "INSERT INTO Neighborhood (Name, Crime_Rate, Nearby_Schools) VALUES (%s, %s, %s)",
                    (name, crime, schools),
                )
                conn.commit()
        flash("Neighborhood added!")
        return redirect(url_for("neighborhoods.list_neighborhoods"))
    return render_template("neighborhoods/add.html")


@bp.route("/edit/<name>", methods=["GET", "POST"])
@role_required("agent")
def edit(name):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT Name, Crime_Rate, Nearby_Schools FROM Neighborhood WHERE Name = %s",
                (name,),
            )
            n = cur.fetchone()
    if not n:
        abort(404)
    if request.method == "POST":
        crime = request.form["crime"]
        schools = request.form["schools"]
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE Neighborhood SET Crime_Rate=%s, Nearby_Schools=%s WHERE Name=%s",
                    (crime, schools, name),
                )
                conn.commit()
        flash("Neighborhood updated!")
        return redirect(url_for("neighborhoods.list_neighborhoods"))
    return render_template("neighborhoods/edit.html", n=n)
