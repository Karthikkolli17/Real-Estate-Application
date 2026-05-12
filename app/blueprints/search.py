from flask import Blueprint, render_template, request

from ..db import get_db_connection

bp = Blueprint("search", __name__)


@bp.route("/search", methods=["GET", "POST"])
def search():
    results = []
    if request.method == "POST":
        location = request.form["location"]
        ptype = request.form.get("ptype")
        min_bed = request.form.get("min_bed")
        max_bed = request.form.get("max_bed")
        min_price = request.form.get("min_price")
        max_price = request.form.get("max_price")
        order_by = request.form.get("order_by")

        query = """
            SELECT p.Property_ID, p.Street, p.City, p.State, p.Zip, p.Price, p.Type, p.Description,
                COALESCE(h.Number_of_rooms, a.Number_of_rooms, v.Number_of_rooms, NULL) as Bedrooms,
                p.Square_Footage, p.Neighborhood, n.Crime_Rate, n.Nearby_Schools,
                a.Floor, l.Purpose_of_land, c.Business_Type
            FROM Property p
            LEFT JOIN House h ON p.Property_ID = h.Property_ID
            LEFT JOIN Apartment a ON p.Property_ID = a.Property_ID
            LEFT JOIN Vacation_Home v ON p.Property_ID = v.Property_ID
            LEFT JOIN Land l ON p.Property_ID = l.Property_ID
            LEFT JOIN Commercial_Building c ON p.Property_ID = c.Property_ID
            LEFT JOIN Neighborhood n ON p.Neighborhood = n.Name
            WHERE p.Availability = TRUE
        """
        params = []
        if location:
            query += " AND p.City = %s"
            params.append(location)
        if ptype:
            query += " AND p.Type = %s"
            params.append(ptype)
        if min_bed:
            query += " AND COALESCE(h.Number_of_rooms, a.Number_of_rooms, v.Number_of_rooms, 0) >= %s"
            params.append(min_bed)
        if max_bed:
            query += " AND COALESCE(h.Number_of_rooms, a.Number_of_rooms, v.Number_of_rooms, 100) <= %s"
            params.append(max_bed)
        if min_price:
            query += " AND p.Price >= %s"
            params.append(min_price)
        if max_price:
            query += " AND p.Price <= %s"
            params.append(max_price)
        if order_by == "price":
            query += " ORDER BY p.Price"
        elif order_by == "bedrooms":
            query += " ORDER BY Bedrooms"

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                results = cur.fetchall()
    return render_template("search/search.html", results=results)
