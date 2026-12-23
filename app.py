from flask import Flask, render_template, request, redirect, flash
import sqlite3
import random

app = Flask(__name__)
app.secret_key = "campus_pulse_secret_key"

def init_db():
    conn = sqlite3.connect('events.db')
    cursor = conn.cursor()
    
    # 1. Events Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            date TEXT NOT NULL,
            venue TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT
        )
    ''')
    
    # 2. Registrations Table with E-Pass code
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            roll_no TEXT NOT NULL,
            dept TEXT NOT NULL,
            epass_code TEXT NOT NULL,
            event_id INTEGER,
            FOREIGN KEY (event_id) REFERENCES events (id)
        )
    ''')
    
    # Initial Sample Events
    cursor.execute("SELECT COUNT(*) FROM events")
    if cursor.fetchone()[0] == 0:
        sample_events = [
            ("TechXelerate 2027", "2027-01-20", "Main Auditorium", "Technical", "Annual inter-college tech fest with coding, web design, and quiz competitions."),
            ("AI & Data Science Summit", "2027-01-28", "Seminar Hall 1", "Workshop", "Hands-on session on generative AI, machine learning pipelines, and career roadmaps."),
            ("Tarang Cultural Fest", "2027-02-10", "Open Air Theatre", "Cultural", "Grand stage for group dance, musical bands, fashion walks, and creative arts."),
            ("24-Hour Hackathon", "2027-02-16", "Advanced Computing Lab", "Technical", "Collaborative coding marathon to build real-world software prototypes with cash awards."),
            ("National Paper Presentation", "2027-02-22", "Conference Room A", "Academic", "Platform for final-year students to showcase innovations and research publications."),
            ("Inter-Dept Sports Trophy", "2027-03-02", "Sports Complex", "Sports", "Track and field, badminton, throwball, and chess tournaments across all branches.")
        ]
        cursor.executemany("INSERT INTO events (title, date, venue, category, description) VALUES (?, ?, ?, ?, ?)", sample_events)
        conn.commit()
        
    conn.close()

init_db()

@app.route('/')
def index():
    conn = sqlite3.connect('events.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, date, venue, category, description FROM events")
    events = cursor.fetchall()
    conn.close()
    return render_template('index.html', events=events)

@app.route('/register', methods=['POST'])
def register():
    name = request.form['student_name']
    roll_no = request.form['roll_no']
    dept = request.form['dept']
    event_id = request.form['event_id']
    
    # Generate Unique E-Pass Token (e.g. EPASS-8421)
    epass_code = f"EPASS-{random.randint(1000, 9999)}"

    conn = sqlite3.connect('events.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO registrations (student_name, roll_no, dept, epass_code, event_id) VALUES (?, ?, ?, ?, ?)",
                   (name, roll_no, dept, epass_code, event_id))
    conn.commit()
    conn.close()

    flash(f"Booking Confirmed for {name}! Your E-Pass: {epass_code}")
    return redirect('/')

@app.route('/admin')
def admin():
    conn = sqlite3.connect('events.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT r.student_name, r.roll_no, r.dept, r.epass_code, e.title 
        FROM registrations r 
        JOIN events e ON r.event_id = e.id
        ORDER BY r.id DESC
    ''')
    records = cursor.fetchall()
    conn.close()
    return render_template('admin.html', records=records)

if __name__ == '__main__':
    app.run(debug=True)
