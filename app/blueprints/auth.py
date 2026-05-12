from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ..db import get_db_connection, get_user_role

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        role = get_user_role(email)
        if role:
            session["user"] = email
            session["role"] = role
            flash(f"Logged in as {email} ({role})")
            return redirect(url_for("main.home"))
        flash("Login failed: User not found.")
    return render_template("auth/login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out.")
    return redirect(url_for("main.home"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]
        name = request.form["name"]
        user_type = request.form["user_type"]
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT 1 FROM "User" WHERE Email = %s', (email,))
                if cur.fetchone():
                    flash("Registration failed: Email already exists.")
                    return redirect(url_for("auth.register"))
                cur.execute('INSERT INTO "User" (Email, Name) VALUES (%s, %s)', (email, name))
                if user_type == "agent":
                    cur.execute(
                        "INSERT INTO Agent (Email, Job_Title, Agency, Contact_Info) VALUES (%s, %s, %s, %s)",
                        (email, request.form.get("job_title"), request.form.get("agency"), request.form.get("contact_info")),
                    )
                elif user_type == "renter":
                    budget = request.form.get("budget", 0.0)
                    move_in_date = request.form.get("move_in_date", "2025-01-01")
                    preferred_location = request.form.get("preferred_location", "")
                    join_rewards = request.form.get("join_rewards") == "on"
                    cur.execute(
                        "INSERT INTO Renter (Email, Budget, Move_in_Date, Preferred_Location) VALUES (%s, %s, %s, %s)",
                        (email, budget, move_in_date, preferred_location),
                    )
                    if join_rewards:
                        cur.execute("INSERT INTO RewardProgram (Email, Points) VALUES (%s, %s)", (email, 0))
                conn.commit()
                flash("Registration successful! Please login.")
                return redirect(url_for("auth.login"))
    return render_template("auth/register.html")
