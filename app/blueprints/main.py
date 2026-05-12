from flask import Blueprint, render_template, session

from ..db import get_db_connection

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    user = session.get("user")
    role = session.get("role")
    name = None
    if user:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT Name FROM "User" WHERE Email = %s', (user,))
                result = cur.fetchone()
                if result:
                    name = result[0]
    return render_template("home.html", user=user, role=role, name=name)
