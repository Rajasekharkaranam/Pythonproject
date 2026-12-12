import json
import os
from pathlib import Path
from datetime import date
from flask import Flask, request, redirect, url_for, flash, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
BASE_DIR = Path(__file__).resolve().parent

FILES = {
    "students": BASE_DIR / "students.json",
    "attendance": BASE_DIR / "attendance.json",
    "performance": BASE_DIR / "performance.json",
}

def load_data(kind):
    path = FILES[kind]
    if not path.exists():
        path.write_text("[]", encoding="utf-8")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

def save_data(kind, data):
    FILES[kind].write_text(json.dumps(data, indent=4), encoding="utf-8")

def page(title, body, **context):
    template = """
    <!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }} | Student Analyzer</title>
    <style>
    *{box-sizing:border-box}body{margin:0;background:#f4f7fb;color:#1e293b;font:15px Arial,sans-serif}
    header{background:#173b70;color:white;padding:22px max(5%,calc((100% - 1100px)/2))}
    header h1{margin:0 0 12px;font-size:23px}nav{display:flex;gap:16px;flex-wrap:wrap}
    nav a{color:white;text-decoration:none;font-weight:bold}.wrap{max-width:1100px;margin:28px auto;padding:0 18px}
    .card{background:white;padding:22px;border-radius:12px;box-shadow:0 3px 14px #0f172a10;margin-bottom:20px}
    .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
    .metric{font-size:28px;font-weight:bold;color:#174b91;margin-top:8px}
    h2{margin-top:0;color:#173b70}input,select{padding:10px;border:1px solid #cbd5e1;border-radius:7px;width:100%;margin:5px 0 13px}
    label{font-weight:bold}button,.btn{background:#1756a1;color:white;border:0;padding:10px 15px;border-radius:7px;cursor:pointer;text-decoration:none;display:inline-block}
    .danger{background:#b42318}.muted{color:#64748b}table{width:100%;border-collapse:collapse;overflow-wrap:anywhere}
    th,td{text-align:left;padding:11px;border-bottom:1px solid #e2e8f0}th{background:#eff5fc}
    .gridform{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}
    .notice{padding:10px;background:#e8f4ff;border-radius:7px;margin-bottom:12px}
    .actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.actions form{margin:0}
    @media(max-width:600px){th,td{padding:7px;font-size:13px}.wrap{margin:16px auto}}
    </style></head><body><header><h1>Student Attendance &amp; Performance Analyzer</h1>
    <nav><a href="/">Dashboard</a><a href="/students">Students</a><a href="/attendance">Attendance</a>
    <a href="/performance">Performance</a><a href="/reports">Reports</a></nav></header>
    <main class="wrap">
    {% for message in get_flashed_messages() %}<div class="notice">{{ message }}</div>{% endfor %}
    {{ body|safe }}
    </main></body></html>"""
    return render_template_string(template, title=title, body=render_template_string(body, **context))

@app.route("/")
def dashboard():
    students = load_data("students")
    attendance = load_data("attendance")
    performance = load_data("performance")
    body = """
    <div class="cards">
      <div class="card"><div class="muted">Total students</div><div class="metric">{{ students|length }}</div></div>
      <div class="card"><div class="muted">Attendance records</div><div class="metric">{{ attendance|length }}</div></div>
      <div class="card"><div class="muted">Performance records</div><div class="metric">{{ performance|length }}</div></div>
    </div>
    <div class="card"><h2>Welcome</h2><p>Manage student details, record daily attendance, enter marks and review academic reports.</p>
    <div class="actions"><a class="btn" href="/students">Manage students</a><a class="btn" href="/attendance">Record attendance</a><a class="btn" href="/performance">Add marks</a></div></div>
    """
    return page("Dashboard", body, students=students, attendance=attendance, performance=performance)

@app.route("/students", methods=["GET", "POST"])
def students_page():
    students = load_data("students")
    if request.method == "POST":
        sid = request.form.get("student_id", "").strip()
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        mobile = request.form.get("mobile", "").strip()
        course = request.form.get("course", "").strip()
        if not all([sid, name, email, mobile, course]):
            flash("Please fill in every student field.")
        elif any(s.get("student_id") == sid for s in students):
            flash("That student ID already exists.")
        else:
            students.append({"student_id": sid, "name": name, "email": email, "mobile": mobile, "course": course})
            save_data("students", students)
            flash("Student added successfully.")
            return redirect(url_for("students_page"))
    body = """
    <div class="card"><h2>Add student</h2><form method="post" class="gridform">
    <div><label>Student ID</label><input name="student_id" required></div>
    <div><label>Name</label><input name="name" required></div>
    <div><label>Email</label><input name="email" type="email" required></div>
    <div><label>Mobile</label><input name="mobile" required></div>
    <div><label>Course</label><input name="course" required></div>
    <div style="align-self:end"><button>Add student</button></div></form></div>
    <div class="card"><h2>Student list</h2><table><tr><th>ID</th><th>Name</th><th>Email</th><th>Mobile</th><th>Course</th><th>Action</th></tr>
    {% for s in students %}<tr><td>{{s.student_id}}</td><td>{{s.name}}</td><td>{{s.email}}</td><td>{{s.mobile}}</td><td>{{s.course}}</td>
    <td><form method="post" action="/students/delete/{{s.student_id}}" onsubmit="return confirm('Delete this student?')"><button class="danger">Delete</button></form></td></tr>
    {% else %}<tr><td colspan="6">No students found.</td></tr>{% endfor %}</table></div>
    """
    return page("Students", body, students=students)

@app.post("/students/delete/<sid>")
def delete_student(sid):
    students = load_data("students")
    if not any(s.get("student_id") == sid for s in students):
        flash("Student not found.")
    else:
        save_data("students", [s for s in students if s.get("student_id") != sid])
        for kind in ("attendance", "performance"):
            save_data(kind, [r for r in load_data(kind) if r.get("student_id") != sid])
        flash("Student and their related records deleted.")
    return redirect(url_for("students_page"))

@app.route("/attendance", methods=["GET", "POST"])
def attendance_page():
    students = load_data("students")
    records = load_data("attendance")
    if request.method == "POST":
        sid = request.form.get("student_id", "")
        status = request.form.get("status", "")
        record_date = request.form.get("date", "")
        if not any(s.get("student_id") == sid for s in students):
            flash("Choose a valid student.")
        elif status not in ("Present", "Absent") or not record_date:
            flash("Enter a date and valid attendance status.")
        else:
            records.append({"student_id": sid, "date": record_date, "status": status})
            save_data("attendance", records)
            flash("Attendance recorded.")
            return redirect(url_for("attendance_page"))
    names = {s["student_id"]: s["name"] for s in students}
    body = """
    <div class="card"><h2>Record attendance</h2><form method="post" class="gridform">
    <div><label>Student</label><select name="student_id" required>{% for s in students %}<option value="{{s.student_id}}">{{s.student_id}} - {{s.name}}</option>{% endfor %}</select></div>
    <div><label>Date</label><input type="date" name="date" value="{{today}}" required></div>
    <div><label>Status</label><select name="status"><option>Present</option><option>Absent</option></select></div>
    <div style="align-self:end"><button>Save attendance</button></div></form></div>
    <div class="card"><h2>Attendance history</h2><table><tr><th>Student ID</th><th>Name</th><th>Date</th><th>Status</th></tr>
    {% for r in records|reverse %}<tr><td>{{r.student_id}}</td><td>{{names.get(r.student_id,'Unknown')}}</td><td>{{r.date}}</td><td>{{r.status}}</td></tr>
    {% else %}<tr><td colspan="4">No attendance records.</td></tr>{% endfor %}</table></div>
    """
    return page("Attendance", body, students=students, records=records, names=names, today=date.today().isoformat())

@app.route("/performance", methods=["GET", "POST"])
def performance_page():
    students = load_data("students")
    records = load_data("performance")
    if request.method == "POST":
        sid = request.form.get("student_id", "")
        subject = request.form.get("subject", "").strip()
        try:
            marks = float(request.form.get("marks", ""))
        except ValueError:
            marks = -1
        if not any(s.get("student_id") == sid for s in students):
            flash("Choose a valid student.")
        elif not subject or not 0 <= marks <= 100:
            flash("Enter a subject and marks between 0 and 100.")
        else:
            records.append({"student_id": sid, "subject": subject, "marks": marks})
            save_data("performance", records)
            flash("Marks saved.")
            return redirect(url_for("performance_page"))
    names = {s["student_id"]: s["name"] for s in students}
    body = """
    <div class="card"><h2>Add performance marks</h2><form method="post" class="gridform">
    <div><label>Student</label><select name="student_id" required>{% for s in students %}<option value="{{s.student_id}}">{{s.student_id}} - {{s.name}}</option>{% endfor %}</select></div>
    <div><label>Subject</label><input name="subject" required></div><div><label>Marks (0-100)</label><input type="number" name="marks" min="0" max="100" step="0.01" required></div>
    <div style="align-self:end"><button>Save marks</button></div></form></div>
    <div class="card"><h2>Performance records</h2><table><tr><th>Student ID</th><th>Name</th><th>Subject</th><th>Marks</th><th>Grade</th></tr>
    {% for r in records|reverse %}<tr><td>{{r.student_id}}</td><td>{{names.get(r.student_id,'Unknown')}}</td><td>{{r.subject}}</td><td>{{"%.2f"|format(r.marks)}}</td><td>{{'A' if r.marks>=80 else 'B' if r.marks>=60 else 'C' if r.marks>=40 else 'F'}}</td></tr>
    {% else %}<tr><td colspan="5">No performance records.</td></tr>{% endfor %}</table></div>
    """
    return page("Performance", body, students=students, records=records, names=names)

@app.route("/reports")
def reports_page():
    students = load_data("students")
    attendance = load_data("attendance")
    performance = load_data("performance")
    rows = []
    for student in students:
        sid = student["student_id"]
        own_att = [r for r in attendance if r.get("student_id") == sid]
        present = sum(1 for r in own_att if r.get("status") == "Present")
        percent = (present / len(own_att) * 100) if own_att else 0
        own_marks = [r for r in performance if r.get("student_id") == sid]
        average = sum(float(r.get("marks", 0)) for r in own_marks) / len(own_marks) if own_marks else 0
        rows.append({"student": student, "total": len(own_att), "present": present, "percent": percent, "average": average})
    body = """
    <div class="card"><h2>Student summary report</h2><p class="muted">Attendance percentage is calculated from the records entered so far.</p>
    <table><tr><th>ID</th><th>Name</th><th>Attendance</th><th>Attendance %</th><th>Average marks</th></tr>
    {% for r in rows %}<tr><td>{{r.student.student_id}}</td><td>{{r.student.name}}</td><td>{{r.present}} / {{r.total}}</td><td>{{"%.1f"|format(r.percent)}}%</td><td>{{"%.1f"|format(r.average) if r.average else 'N/A'}}</td></tr>
    {% else %}<tr><td colspan="5">No student data.</td></tr>{% endfor %}</table></div>
    """
    return page("Reports", body, rows=rows)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=False)
