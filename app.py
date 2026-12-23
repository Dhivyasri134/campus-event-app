import sqlite3
import random
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "sdnb_vaishnav_secure_key_2026"

DB_NAME = "campus_events.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            security_pin TEXT NOT NULL DEFAULT 'SDNB2026'
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            event_date TEXT NOT NULL,
            deadline TEXT NOT NULL,
            venue TEXT NOT NULL,
            description TEXT NOT NULL,
            sub_events TEXT DEFAULT 'General Entry'
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            roll_no TEXT NOT NULL,
            department TEXT NOT NULL,
            email TEXT NOT NULL,
            event_id INTEGER NOT NULL,
            selected_game TEXT DEFAULT 'General',
            epass_code TEXT UNIQUE NOT NULL,
            reg_time TEXT NOT NULL,
            FOREIGN KEY (event_id) REFERENCES events (id)
        )
    ''')

    # Ensure dynamic security_pin column exists
    try:
        c.execute("ALTER TABLE admin_users ADD COLUMN security_pin TEXT NOT NULL DEFAULT 'SDNB2026'")
    except sqlite3.OperationalError:
        pass

    try:
        c.execute("ALTER TABLE events ADD COLUMN sub_events TEXT DEFAULT 'General Entry'")
    except sqlite3.OperationalError:
        pass

    try:
        c.execute("ALTER TABLE registrations ADD COLUMN selected_game TEXT DEFAULT 'General'")
    except sqlite3.OperationalError:
        pass

    # Default Admin with Default PIN
    c.execute("SELECT COUNT(*) FROM admin_users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO admin_users (username, password, security_pin) VALUES (?, ?, ?)", ("admin", "admin123", "SDNB2026"))

    # Sample Events
    c.execute("SELECT COUNT(*) FROM events")
    if c.fetchone()[0] == 0:
        sample_events = [
            (
                "TechnoVerse Symposium 2026",
                "Technical",
                "2026-04-15",
                "2026-12-30",
                "Main Auditorium",
                "Inter-departmental technical symposium featuring exciting coding and logic rounds.",
                "Tech Quiz, Code Debugging, Paper Presentation, Web Designing"
            ),
            (
                "Vaishnav Cultural Fest",
                "Cultural",
                "2026-04-20",
                "2026-12-30",
                "Open Air Theatre",
                "Celebrate talent, creativity, and stage performance across departments.",
                "Act Out Now, Classical Dance, Solo Singing, Rangoli Art"
            ),
            (
                "Bio-Innovate Workshop",
                "Workshop",
                "2026-04-25",
                "2026-12-30",
                "Seminar Hall B",
                "Hands-on workshop on Bioinformatics tools, genomic data, and AI in healthcare.",
                "Genomic Tool Demo, Poster Presentation, Bio-Quiz"
            )
        ]
        c.executemany('''
            INSERT INTO events (title, category, event_date, deadline, venue, description, sub_events)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', sample_events)

    conn.commit()
    conn.close()

init_db()

@app.after_request
def add_security_headers(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route("/", methods=["GET", "POST"])
def index():
    conn = get_db_connection()
    today_str = datetime.now().strftime("%Y-%m-%d")
    generated_pass = None

    if request.method == "POST":
        student_name = request.form.get("student_name", "").strip()
        roll_no = request.form.get("roll_no", "").strip().upper()
        department = request.form.get("department", "").strip()
        email = request.form.get("email", "").strip()
        event_id = request.form.get("event_id")
        selected_game = request.form.get("selected_game", "General").strip()

        event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if not event:
            flash("Invalid event selected.", "danger")
        elif today_str > event["deadline"]:
            flash("Registration for this event has already closed!", "danger")
        else:
            existing = conn.execute(
                "SELECT * FROM registrations WHERE roll_no = ? AND event_id = ?",
                (roll_no, event_id)
            ).fetchone()

            if existing:
                flash(f"Roll No {roll_no} is already registered for {event['title']}! Pass Code: {existing['epass_code']}", "warning")
                generated_pass = {
                    "name": existing["student_name"],
                    "roll_no": existing["roll_no"],
                    "dept": existing["department"],
                    "event_title": event["title"],
                    "selected_game": existing["selected_game"],
                    "venue": event["venue"],
                    "event_date": event["event_date"],
                    "code": existing["epass_code"],
                    "reg_time": existing["reg_time"]
                }
            else:
                epass_code = f"SDNB-{random.randint(10000, 99999)}"
                reg_time = datetime.now().strftime("%d %b %Y, %I:%M %p")
                conn.execute('''
                    INSERT INTO registrations (student_name, roll_no, department, email, event_id, selected_game, epass_code, reg_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (student_name, roll_no, department, email, event_id, selected_game, epass_code, reg_time))
                conn.commit()

                flash("Registration successful! Your Digital E-Pass is generated below.", "success")
                generated_pass = {
                    "name": student_name,
                    "roll_no": roll_no,
                    "dept": department,
                    "event_title": event["title"],
                    "selected_game": selected_game,
                    "venue": event["venue"],
                    "event_date": event["event_date"],
                    "code": epass_code,
                    "reg_time": reg_time
                }

    events = conn.execute("SELECT * FROM events ORDER BY event_date ASC").fetchall()
    conn.close()
    return render_template("index.html", events=events, today=today_str, generated_pass=generated_pass)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db_connection()
        admin = conn.execute(
            "SELECT * FROM admin_users WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()

        if admin:
            session["admin_logged_in"] = True
            session["admin_user"] = admin["username"]
            flash("Welcome to the Secure Admin Console!", "success")
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Invalid Admin Username or Password!", "danger")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out securely.", "info")
    return redirect(url_for("index"))

@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():
    if not session.get("admin_logged_in"):
        flash("Please login as Admin to access this page.", "warning")
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        event_date = request.form.get("event_date", "").strip()
        deadline = request.form.get("deadline", "").strip()
        venue = request.form.get("venue", "").strip()
        description = request.form.get("description", "").strip()
        sub_events = request.form.get("sub_events", "General Entry").strip()

        if title and event_date and deadline:
            conn.execute('''
                INSERT INTO events (title, category, event_date, deadline, venue, description, sub_events)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (title, category, event_date, deadline, venue, description, sub_events))
            conn.commit()
            flash(f"New Event '{title}' published successfully!", "success")
            return redirect(url_for("admin_dashboard"))

    events = conn.execute("SELECT * FROM events ORDER BY id DESC").fetchall()
    registrations = conn.execute('''
        SELECT r.*, e.title as event_title, e.event_date
        FROM registrations r
        JOIN events e ON r.event_id = e.id
        ORDER BY r.id DESC
    ''').fetchall()
    conn.close()

    return render_template("admin.html", events=events, registrations=registrations)

@app.route("/change-password", methods=["POST"])
def change_password():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    current_password = request.form.get("current_password", "").strip()
    security_pin = request.form.get("security_pin", "").strip()
    new_password = request.form.get("new_password", "").strip()

    conn = get_db_connection()
    admin = conn.execute(
        "SELECT * FROM admin_users WHERE username = ?",
        (session.get("admin_user", "admin"),)
    ).fetchone()

    if not admin or admin["password"] != current_password:
        conn.close()
        flash("❌ Security Alert: Current password is incorrect!", "danger")
        return redirect(url_for("admin_dashboard"))

    if admin["security_pin"] != security_pin:
        conn.close()
        flash("❌ Security Alert: Current Security PIN is incorrect!", "danger")
        return redirect(url_for("admin_dashboard"))

    if len(new_password) < 6:
        conn.close()
        flash("⚠️ New password must be at least 6 characters long.", "warning")
        return redirect(url_for("admin_dashboard"))

    conn.execute(
        "UPDATE admin_users SET password = ? WHERE username = ?",
        (new_password, session.get("admin_user", "admin"))
    )
    conn.commit()
    conn.close()

    flash("✅ Admin password updated securely!", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/change-pin", methods=["POST"])
def change_pin():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    current_password = request.form.get("current_password_pin", "").strip()
    current_pin = request.form.get("current_pin", "").strip()
    new_pin = request.form.get("new_pin", "").strip()

    conn = get_db_connection()
    admin = conn.execute(
        "SELECT * FROM admin_users WHERE username = ?",
        (session.get("admin_user", "admin"),)
    ).fetchone()

    if not admin or admin["password"] != current_password:
        conn.close()
        flash("❌ Security Alert: Current password is incorrect!", "danger")
        return redirect(url_for("admin_dashboard"))

    if admin["security_pin"] != current_pin:
        conn.close()
        flash("❌ Security Alert: Current Security PIN is incorrect!", "danger")
        return redirect(url_for("admin_dashboard"))

    if len(new_pin) < 4:
        conn.close()
        flash("⚠️ New Security PIN must be at least 4 characters long.", "warning")
        return redirect(url_for("admin_dashboard"))

    conn.execute(
        "UPDATE admin_users SET security_pin = ? WHERE username = ?",
        (new_pin, session.get("admin_user", "admin"))
    )
    conn.commit()
    conn.close()

    flash("✅ Master Security PIN updated successfully!", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/delete-event/<int:event_id>", methods=["POST"])
def delete_event(event_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    conn = get_db_connection()
    conn.execute("DELETE FROM registrations WHERE event_id = ?", (event_id,))
    conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()
    flash("Event removed successfully.", "info")
    return redirect(url_for("admin_dashboard"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
