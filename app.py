
from datetime import date, datetime
from functools import wraps
import os
import io
import joblib

from flask import (
    Flask, render_template, redirect, url_for,
    request, flash, make_response
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


app = Flask(__name__)

# Load trained ML model
MODEL_PATH = os.path.join(os.path.dirname(__file__), "risk_model.pkl")
ml_model = joblib.load(MODEL_PATH)

app.config["SECRET_KEY"] = "change-this-secret-key-before-deployment"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///students.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"


# ---------------- DATABASE MODELS ----------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(80), default="AI & DS")
    year = db.Column(db.String(20), default="III Year")

    attendance = db.relationship(
        "Attendance",
        backref="student",
        lazy=True,
        cascade="all, delete-orphan"
    )

    marks = db.relationship(
        "Mark",
        backref="student",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    class_date = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(10), nullable=False)


class Mark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    internal_score = db.Column(db.Float, nullable=False, default=0)
    max_score = db.Column(db.Float, nullable=False, default=100)
    quiz_score = db.Column(db.Float, nullable=False, default=0)
    assignment_percent = db.Column(db.Float, nullable=False, default=0)


# ---------------- LOGIN AND ROLE MANAGEMENT ----------------

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("dashboard"))

            return fn(*args, **kwargs)

        return wrapped

    return decorator


# ---------------- STUDENT METRICS AND ML PREDICTION ----------------

def student_metrics(student):
    records = Attendance.query.filter_by(student_id=student.id).all()

    total = len(records)
    present = sum(1 for r in records if r.status == "Present")

    attendance_pct = (present / total * 100) if total else 0

    marks = Mark.query.filter_by(student_id=student.id).all()

    internal_pct = (
        sum(
            (m.internal_score / m.max_score * 100)
            for m in marks if m.max_score > 0
        ) / len(marks)
    ) if marks else 0

    quiz_pct = (
        sum(m.quiz_score for m in marks) / len(marks)
    ) if marks else 0

    assignment_pct = (
        sum(m.assignment_percent for m in marks) / len(marks)
    ) if marks else 0

    # Weighted risk score
    risk = (
        0.35 * (100 - attendance_pct)
        + 0.40 * (100 - internal_pct)
        + 0.15 * (100 - quiz_pct)
        + 0.10 * (100 - assignment_pct)
    )

    # Machine Learning prediction
    level = ml_model.predict([[
        attendance_pct,
        internal_pct,
        quiz_pct,
        assignment_pct
    ]])[0]

    suggestions = []

    if attendance_pct < 75:
        suggestions.append(
            "Meet your faculty advisor and plan to attend upcoming classes regularly."
        )

    if internal_pct < 50:
        suggestions.append(
            "Review the topics covered in internal assessments and ask for a revision session."
        )

    if quiz_pct < 50:
        suggestions.append(
            "Practise short quizzes for the subjects with lower scores."
        )

    if assignment_pct < 70:
        suggestions.append(
            "Check pending assignments and agree on submission dates with faculty."
        )

    if not suggestions:
        suggestions.append(
            "Keep up the current progress and continue reviewing your subject-wise performance."
        )

    return {
        "attendance": round(attendance_pct, 1),
        "internal": round(internal_pct, 1),
        "quiz": round(quiz_pct, 1),
        "assignment": round(assignment_pct, 1),
        "risk": round(risk, 1),
        "level": level,
        "suggestions": suggestions,
        "total_classes": total,
        "present": present
    }


# ---------------- DELETE DEMO STUDENTS ----------------

@app.route("/delete-demo-students", methods=["POST"])
@role_required("admin")
def delete_demo_students():

    demo_students = {
        "AI001": "Ananya Kumar",
        "AI002": "Bharath Raj",
        "AI003": "Charu Devi",
        "AI004": "Deepak S",
        "AI005": "Ezhil M"
    }

    deleted_count = 0

    for roll_no, name in demo_students.items():

        student = Student.query.filter_by(
            roll_no=roll_no,
            name=name
        ).first()

        if student:
            User.query.filter_by(student_id=student.id).delete()
            db.session.delete(student)
            deleted_count += 1

    db.session.commit()

    flash(
        f"{deleted_count} demo student record(s) deleted.",
        "success"
    )

    return redirect(url_for("students"))


# ---------------- HOME ----------------

@app.route("/")
def home():
    return redirect(
        url_for("dashboard")
        if current_user.is_authenticated
        else url_for("login")
    )


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "student":

        student = db.session.get(Student, current_user.student_id)

        metrics = student_metrics(student)

        return render_template(
            "student_dashboard.html",
            student=student,
            metrics=metrics
        )

    students = Student.query.order_by(Student.roll_no).all()

    rows = [
        {"student": s, "metrics": student_metrics(s)}
        for s in students
    ]

    counts = {
        "Low": 0,
        "Medium": 0,
        "High": 0
    }

    for row in rows:
        counts[row["metrics"]["level"]] += 1

    avg_attendance = (
        round(
            sum(r["metrics"]["attendance"] for r in rows) / len(rows),
            1
        )
        if rows else 0
    )

    return render_template(
        "dashboard.html",
        rows=rows,
        counts=counts,
        avg_attendance=avg_attendance
    )


# ---------------- STUDENT MANAGEMENT ----------------

@app.route("/students", methods=["GET", "POST"])
@role_required("admin")
def students():

    if request.method == "POST":

        roll_no = request.form.get("roll_no", "").strip()
        name = request.form.get("name", "").strip()

        if not roll_no or not name:
            flash(
                "Roll number and student name are required.",
                "danger"
            )

        elif Student.query.filter_by(roll_no=roll_no).first():
            flash(
                "That roll number already exists.",
                "danger"
            )

        else:
            s = Student(
                roll_no=roll_no,
                name=name,
                department=request.form.get("department", "AI & DS"),
                year=request.form.get("year", "III Year")
            )

            db.session.add(s)
            db.session.commit()

            flash(
                "Student added. Create a login from the database seed/admin process if needed.",
                "success"
            )

            return redirect(url_for("students"))

    return render_template(
        "students.html",
        students=Student.query.order_by(Student.roll_no).all()
    )


# ---------------- INDIVIDUAL STUDENT DETAILS ----------------

@app.route("/student-details/<int:student_id>")
@role_required("admin", "faculty")
def student_details(student_id):

    student = Student.query.get_or_404(student_id)

    metrics = student_metrics(student)

    return render_template(
        "student_details.html",
        student=student,
        metrics=metrics
    )


# ---------------- PDF REPORT DOWNLOAD ----------------

@app.route("/student-report/<int:student_id>")
@role_required("admin", "faculty")
def student_report(student_id):

    student = Student.query.get_or_404(student_id)

    metrics = student_metrics(student)

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4

    y = height - 60

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(
        50,
        y,
        "Student Academic Risk Report"
    )

    y -= 45

    pdf.setFont("Helvetica", 12)

    details = [
        f"Student Name: {student.name}",
        f"Roll Number: {student.roll_no}",
        f"Department: {student.department}",
        f"Year: {student.year}",
        f"Attendance: {metrics['attendance']}%",
        f"Internal Marks: {metrics['internal']}%",
        f"Quiz Marks: {metrics['quiz']}%",
        f"Assignment: {metrics['assignment']}%",
        f"Risk Score: {metrics['risk']} / 100",
        f"ML Predicted Risk Level: {metrics['level']}"
    ]

    for detail in details:
        pdf.drawString(50, y, detail)
        y -= 25

    y -= 15

    pdf.setFont("Helvetica-Bold", 13)

    pdf.drawString(
        50,
        y,
        "Improvement Suggestions"
    )

    y -= 25

    pdf.setFont("Helvetica", 10)

    for suggestion in metrics["suggestions"]:

        if y < 60:
            pdf.showPage()
            y = height - 60
            pdf.setFont("Helvetica", 10)

        pdf.drawString(
            60,
            y,
            "- " + suggestion[:100]
        )

        y -= 20

    pdf.save()

    response = make_response(buffer.getvalue())

    response.headers["Content-Type"] = "application/pdf"

    response.headers["Content-Disposition"] = (
        f"attachment; filename={student.roll_no}_report.pdf"
    )

    return response


# ---------------- ATTENDANCE MANAGEMENT ----------------

@app.route("/attendance", methods=["GET", "POST"])
@role_required("admin", "faculty")
def attendance():

    all_students = Student.query.order_by(Student.roll_no).all()

    if request.method == "POST":

        student_id = request.form.get("student_id", type=int)
        subject = request.form.get("subject", "").strip()
        class_date = request.form.get("class_date", "")
        status = request.form.get("status", "")

        student = (
            db.session.get(Student, student_id)
            if student_id else None
        )

        if not student or not subject or status not in ("Present", "Absent"):

            flash(
                "Please provide valid attendance details.",
                "danger"
            )

        else:

            try:
                d = datetime.strptime(
                    class_date,
                    "%Y-%m-%d"
                ).date()

            except ValueError:
                d = date.today()

            existing = Attendance.query.filter_by(
                student_id=student_id,
                subject=subject,
                class_date=d
            ).first()

            if existing:
                existing.status = status

            else:
                db.session.add(
                    Attendance(
                        student_id=student_id,
                        subject=subject,
                        class_date=d,
                        status=status
                    )
                )

            db.session.commit()

            flash("Attendance saved.", "success")

            return redirect(url_for("attendance"))

    records = Attendance.query.order_by(
        Attendance.class_date.desc()
    ).limit(100).all()

    return render_template(
        "attendance.html",
        students=all_students,
        records=records,
        today=date.today().isoformat()
    )


# ---------------- MARKS MANAGEMENT ----------------

@app.route("/marks", methods=["GET", "POST"])
@role_required("admin", "faculty")
def marks():

    all_students = Student.query.order_by(Student.roll_no).all()

    if request.method == "POST":

        student_id = request.form.get("student_id", type=int)
        subject = request.form.get("subject", "").strip()

        internal = request.form.get("internal_score", type=float)
        maximum = request.form.get("max_score", type=float)
        quiz = request.form.get("quiz_score", type=float)
        assignment = request.form.get("assignment_percent", type=float)

        if (
            not student_id
            or not subject
            or None in (internal, maximum, quiz, assignment)
            or maximum <= 0
        ):

            flash(
                "Enter valid marks and a maximum score greater than zero.",
                "danger"
            )

        elif not (
            0 <= internal <= maximum
            and 0 <= quiz <= 100
            and 0 <= assignment <= 100
        ):

            flash(
                "Marks must be within the permitted ranges.",
                "danger"
            )

        else:

            db.session.add(
                Mark(
                    student_id=student_id,
                    subject=subject,
                    internal_score=internal,
                    max_score=maximum,
                    quiz_score=quiz,
                    assignment_percent=assignment
                )
            )

            db.session.commit()

            flash(
                "Academic performance saved.",
                "success"
            )

            return redirect(url_for("marks"))

    records = Mark.query.order_by(
        Mark.id.desc()
    ).limit(100).all()

    return render_template(
        "marks.html",
        students=all_students,
        records=records
    )


# ---------------- RISK ANALYSIS ----------------

@app.route("/risk")
@role_required("admin", "faculty")
def risk_dashboard():

    rows = [
        {
            "student": s,
            "metrics": student_metrics(s)
        }
        for s in Student.query.order_by(Student.roll_no).all()
    ]

    rows.sort(
        key=lambda x: x["metrics"]["risk"],
        reverse=True
    )

    return render_template(
        "risk.html",
        rows=rows
    )


# ---------------- DEMO DATA ----------------

@app.route("/seed-demo")
def seed_demo():

    if User.query.first():
        return (
            "Demo data already exists. Delete the SQLite database to reseed.",
            400
        )

    demo_students = [
        Student(roll_no="AI001", name="Ananya Kumar"),
        Student(roll_no="AI002", name="Bharath Raj"),
        Student(roll_no="AI003", name="Charu Devi"),
        Student(roll_no="AI004", name="Deepak S"),
        Student(roll_no="AI005", name="Ezhil M")
    ]

    db.session.add_all(demo_students)
    db.session.flush()

    accounts = [
        ("admin", "admin123", "admin", None),
        ("faculty", "faculty123", "faculty", None),
        ("student1", "student123", "student", demo_students[0].id),
        ("student2", "student123", "student", demo_students[1].id)
    ]

    for username, password, role, sid in accounts:

        u = User(
            username=username,
            role=role,
            student_id=sid
        )

        u.set_password(password)

        db.session.add(u)

    for idx, student in enumerate(demo_students):

        for n in range(20):

            db.session.add(
                Attendance(
                    student_id=student.id,
                    subject="Data Science",
                    class_date=(
                        date(2026, 1, 1)
                        if n == 0
                        else date(2026, 1, min(n + 1, 28))
                    ),
                    status="Absent" if n >= (13 + idx) else "Present"
                )
            )

        db.session.add(
            Mark(
                student_id=student.id,
                subject="Data Science",
                internal_score=[78, 45, 35, 62, 88][idx],
                max_score=100,
                quiz_score=[80, 50, 38, 65, 90][idx],
                assignment_percent=[90, 60, 45, 70, 95][idx]
            )
        )

    db.session.commit()

    return (
        "Demo data created. Login: admin/admin123, "
        "faculty/faculty123, student1/student123. Go to /login."
    )


# ---------------- DATABASE INITIALIZATION ----------------

with app.app_context():
    db.create_all()


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    app.run(debug=True)
