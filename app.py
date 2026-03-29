from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

app.secret_key = "placementportal"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///placement.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# MODELS


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))

    role = db.Column(db.String(20))
    is_approved = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student_profile = db.relationship("StudentProfile", back_populates="user")
    company_profile = db.relationship("CompanyProfile", back_populates="user")


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    student_name = db.Column(db.String(100))
    department = db.Column(db.String(100))
    cgpa = db.Column(db.Float)
    resume = db.Column(db.String(200))

    user = db.relationship("User", back_populates="student_profile")
    applications = db.relationship("Application", back_populates="student")


class CompanyProfile(db.Model):
    __tablename__ = "company_profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    company_name = db.Column(db.String(150))
    industry = db.Column(db.String(100))
    website = db.Column(db.String(150))
    description = db.Column(db.Text)
    location = db.Column(db.String(100))
    company_size = db.Column(db.String(50))

    user = db.relationship("User", back_populates="company_profile")
    jobs = db.relationship("Job", back_populates="company")


class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)

    company_id = db.Column(db.Integer, db.ForeignKey("company_profiles.id"))

    title = db.Column(db.String(150))
    skills = db.Column(db.String(200))
    salary = db.Column(db.String(50))

    is_approved = db.Column(db.Boolean, default=False)
    is_closed = db.Column(db.Boolean, default=False)

    company = db.relationship("CompanyProfile", back_populates="jobs")
    applications = db.relationship("Application", back_populates="job")


class Application(db.Model):
    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)

    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"))
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id"))

    status = db.Column(db.String(50), default="Applied")
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)

    job = db.relationship("Job", back_populates="applications")
    student = db.relationship("StudentProfile", back_populates="applications")


# HOME

@app.route("/")
def home():
    return render_template("index.html")


# LOGIN

@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if not user:
            return "User not found"

        if user.password != password:
            return "Wrong password"

        session["user_id"] = user.id
        session["role"] = user.role

        if user.role == "admin":
            return redirect("/admin_dashboard")

        if user.role == "company":

            if not user.is_approved:
                return "Waiting for admin approval"

            company = CompanyProfile.query.filter_by(user_id=user.id).first()

            if company:
                return redirect("/company_profile")
            else:
                return redirect("/company_dashboard")

        if user.role == "student":

            student = StudentProfile.query.filter_by(user_id=user.id).first()

            if student:
                return redirect("/student_profile_page")
            else:
                return redirect("/student_dashboard")

    return render_template("login.html")


# REGISTER

@app.route("/reg", methods=["GET","POST"])
def reg():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        if User.query.filter_by(email=email).first():
            return "Email already exists"

        user = User(
            name=name,
            email=email,
            password=password,
            role=role,
            is_approved=False if role=="company" else True
        )

        db.session.add(user)
        db.session.commit()

        return redirect("/login")

    return render_template("reg.html")



# COMPANY DASHBOARD

@app.route("/company_dashboard")
def company_dashboard():

    if "user_id" not in session:
        return redirect("/login")

    return render_template("company_dashboard.html")


@app.route("/company_profile", methods=["GET","POST"])
def company_profile():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        company = CompanyProfile(
            user_id=session["user_id"],
            company_name=request.form["company_name"],
            industry=request.form["industry"],
            website=request.form["website"],
            location=request.form["location"],
            company_size=request.form["company_size"],
            description=request.form["description"]
        )

        db.session.add(company)
        db.session.commit()

        return redirect("/company_profile")

    company = CompanyProfile.query.filter_by(user_id=session["user_id"]).first()

    return render_template("company_profile.html", company=company)



# POST JOB
@app.route("/post_job", methods=["GET","POST"])
def post_job():

    company = CompanyProfile.query.filter_by(user_id=session["user_id"]).first()

    if request.method == "POST":

        job = Job(
            company_id=company.id,
            title=request.form["title"],
            skills=request.form["skills"],
            salary=request.form["salary"]
        )

        db.session.add(job)
        db.session.commit()

        return redirect("/company_profile")

    return render_template("post_job.html")


# STUDENT
@app.route("/student_dashboard")
def student_dashboard():
    return render_template("student_dashboard.html")


@app.route("/student_profile", methods=["POST"])
def student_profile():

    if "user_id" not in session:
        return redirect("/login")

    student = StudentProfile(
        user_id=session["user_id"],
        student_name=request.form["student_name"],
        department=request.form["department"],
        cgpa=float(request.form["cgpa"]),
        resume=request.form["resume"]
    )

    db.session.add(student)
    db.session.commit()

    return redirect("/student_profile_page")


@app.route("/student_profile_page")
def student_profile_page():

    student = StudentProfile.query.filter_by(user_id=session["user_id"]).first()

    return render_template("student_profile.html", student=student)


@app.route("/applied_jobs")
def applied_jobs():

    if "user_id" not in session:
        return redirect("/login")

    student = StudentProfile.query.filter_by(user_id=session["user_id"]).first()

    applications = Application.query.filter_by(student_id=student.id).all()

    return render_template(
        "applied_jobs.html",
        applications=applications
    )

@app.route("/jobs")
def view_jobs():

    if "user_id" not in session:
        return redirect("/login")

    jobs = Job.query.filter_by(is_approved=True).all()

    student = StudentProfile.query.filter_by(user_id=session["user_id"]).first()

    applications = Application.query.filter_by(student_id=student.id).all()

    applied_jobs = [app.job_id for app in applications]

    return render_template(
        "jobs.html",
        jobs=jobs,
        applied_jobs=applied_jobs
    )

@app.route("/apply_job/<int:job_id>")
def apply_job(job_id):

    student = StudentProfile.query.filter_by(user_id=session["user_id"]).first()

    # check IF already applied
    existing = Application.query.filter_by(
        job_id=job_id,
        student_id=student.id
    ).first()

    if existing:
        return "You have already applied for this job"

    application = Application(
        job_id=job_id,
        student_id=student.id
    )

    db.session.add(application)
    db.session.commit()

    return redirect("/jobs")


@app.route("/applicants/<int:job_id>")
def applicants(job_id):

    if "user_id" not in session:
        return redirect("/login")

    
    
    # all applications for that job
    applications = Application.query.filter_by(job_id=job_id).all()

    job = Job.query.get(job_id)

    return render_template(
        "applicants.html",
        applications=applications,
        job=job
    )


@app.route("/approve_applicant/<int:id>")
def approve_applicant(id):

    application = Application.query.get(id)

    if application:
        application.status = "Approved"
        db.session.commit()

    return redirect(request.referrer)

@app.route("/reject_applicant/<int:id>")
def reject_applicant(id):

    application = Application.query.get(id)

    if application:
        application.status = "Rejected"
        db.session.commit()

    return redirect(request.referrer)

@app.route("/company_jobs")
def company_jobs():

    if "user_id" not in session:
        return redirect("/login")

    company = CompanyProfile.query.filter_by(user_id=session["user_id"]).first()

    jobs = Job.query.filter_by(company_id=company.id).all()

    return render_template("company_jobs.html", jobs=jobs)


#ADMIN

@app.route("/admin_dashboard")
def admin_dashboard():

    if session["role"] != "admin":
        return redirect("/login")

    total_students = User.query.filter_by(role="student").count()
    total_companies = User.query.filter_by(role="company").count()
    total_jobs = Job.query.count()
    total_applications = Application.query.count()

    companies = User.query.filter_by(role="company", is_approved=False).all()
    jobs = Job.query.all()

    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_companies=total_companies,
        total_jobs=total_jobs,
        total_applications=total_applications,
        companies=companies,
        jobs=jobs
    )


@app.route("/approve_company/<int:id>")
def approve_company(id):

    user = User.query.get(id)
    user.is_approved = True

    db.session.commit()

    return redirect("/admin_dashboard")


@app.route("/reject_company/<int:id>")
def reject_company(id):

    user = User.query.get(id)

    db.session.delete(user)
    db.session.commit()

    return redirect("/admin_dashboard")


@app.route("/approve_job/<int:id>")
def approve_job(id):

    job = Job.query.get(id)
    job.is_approved = True

    db.session.commit()

    return redirect("/admin_dashboard")


@app.route("/reject_job/<int:id>")
def reject_job(id):

    job = Job.query.get(id)

    db.session.delete(job)
    db.session.commit()

    return redirect("/admin_dashboard")

@app.route("/admin_students")
def admin_students():

    if session.get("role") != "admin":
        return redirect("/login")

    students = StudentProfile.query.all()

    return render_template("admin_students.html", students=students)

@app.route("/admin_companies")
def admin_companies():

    if session.get("role") != "admin":
        return redirect("/login")

    companies = CompanyProfile.query.all()

    return render_template("admin_companies.html", companies=companies)

@app.route("/admin_jobs")
def admin_jobs():

    jobs = Job.query.all()

    return render_template("admin_jobs.html", jobs=jobs)

@app.route("/admin_applications")
def admin_applications():

    applications = Application.query.all()

    return render_template("admin_applications.html", applications=applications)



# =====================
# LOGOUT
# =====================

@app.route("/logout")
def logout():

    session.clear()
    return redirect("/login")



# =====================
# CREATE ADMIN
# =====================

if __name__ == "__main__":

    with app.app_context():

        db.create_all()

        admin = User.query.filter_by(role="admin").first()

        if not admin:

            admin = User(
                name="Admin",
                email="admin@gmail.com",
                password="admin123",
                role="admin",
                is_approved=True
            )

            db.session.add(admin)
            db.session.commit()

    app.run(debug=True)