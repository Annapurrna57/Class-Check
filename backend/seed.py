import os
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from app.config import Config
from app.database import init_db, db_session, Base, engine
from app.models import User, Student, Professor, Assignment, Submission
from app.utils.timezone import get_now_ist, IST

def seed_database(reset_all=True):
    print("Initializing ClassCheck database with fresh schema and demo accounts...")
    
    if reset_all:
        print("Clearing all previous database records and uploaded files for fresh website initialization...")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        
        # Clean uploads folder
        if Config.UPLOAD_FOLDER.exists():
            for item in Config.UPLOAD_FOLDER.iterdir():
                if item.is_file() and item.name != '.gitkeep':
                    try:
                        item.unlink()
                    except Exception:
                        pass
    else:
        init_db()

    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

    # 1. ONE Demo Professor Account (Prof. Arvind Sharma)
    print("Creating Demo Professor: Prof. Arvind Sharma (prof.sharma)...")
    prof_user = User(
        username="prof.sharma",
        email="sharma@college.edu",
        role="professor",
        name="Prof. Arvind Sharma"
    )
    prof_user.set_password("Password@123")
    db_session.add(prof_user)
    db_session.flush()

    prof = Professor(
        user_id=prof_user.id,
        employee_id="EMP101",
        professor_name="Prof. Arvind Sharma",
        email="sharma@college.edu",
        department="Computer Science & Engineering"
    )
    db_session.add(prof)
    db_session.flush()

    # 2. ONE Demo Student Account (Rahul Verma - Roll: 23CSE101, Class: CSE, Section: 1)
    print("Creating Demo Student: Rahul Verma (Roll: 23CSE101, Class: CSE, Section: 1)...")
    student_user = User(
        username="23cse101",
        email="rahul@college.edu",
        role="student",
        name="Rahul Verma"
    )
    student_user.set_password("Password@123")
    db_session.add(student_user)
    db_session.flush()

    student = Student(
        user_id=student_user.id,
        roll_number="23CSE101",
        email="rahul@college.edu",
        class_name="CSE",
        section="1",
        assigned_subjects="Database Management Systems, Java Programming, Python for Data Science"
    )
    db_session.add(student)
    db_session.flush()

    # 3. Create Coursework: EXACTLY ONE sample assignment for Class: CSE, Section: 1
    now_ist = get_now_ist()

    due_d1 = (now_ist + timedelta(days=3)).strftime("%Y-%m-%d")
    iso_d1 = datetime.strptime(f"{due_d1} 23:59", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    assign_dbms1 = Assignment(
        title="Assignment 1: Relational Schema Normalization (3NF & BCNF)",
        subject="Database Management Systems",
        questions=(
            "Given relation R(A, B, C, D, E, F) with Functional Dependencies F = { A -> BC, CD -> E, B -> D, E -> A }:\n"
            "1. Find candidate keys of R.\n"
            "2. Identify the highest normal form satisfied.\n"
            "3. Decompose R into 3NF and check dependency preservation.\n"
            "4. Submit solution as a single document (PDF, DOC, DOCX, PNG, JPG)."
        ),
        class_name="CSE",
        section="1",
        professor_id=prof.id,
        deadline_date=due_d1,
        deadline_time="23:59",
        deadline_iso=iso_d1,
        allow_resubmission=True,
        created_at=now_ist - timedelta(days=2)
    )
    db_session.add(assign_dbms1)
    db_session.flush()

    # 4. Sample Submission on DBMS Assignment 1 by Rahul Verma
    sample_filename = "assign1_stud1_dbms_solution.pdf"
    sample_path = Config.UPLOAD_FOLDER / sample_filename
    sample_content = (
        b"%PDF-1.4\n1 0 obj << /Title (Rahul Verma - DBMS Normalization Assignment) >> endobj\n"
        b"2 0 obj << /Author (Rahul Verma) >> endobj\n"
        b"stream\nClassCheck Sample Assignment Document: Relational Normalization Solutions.\nendstream\n"
        b"%%EOF\n"
    )
    with open(sample_path, "wb") as f:
        f.write(sample_content)

    sub1 = Submission(
        assignment_id=assign_dbms1.id,
        student_id=student.id,
        file_name="DBMS_Normalization_Rahul_23CSE101.pdf",
        stored_file_path=sample_filename,
        file_type="pdf",
        file_size=sample_path.stat().st_size,
        submitted_at=now_ist - timedelta(hours=4),
        verification_status="Submitted - Pending Verification"
    )
    db_session.add(sub1)

    db_session.commit()
    print("Database successfully wiped and initialized with clean data!")
    print("\n--- DEMO CREDENTIALS ---")
    print("Professor: prof.sharma (or sharma@college.edu) | Password: Password@123")
    print("Student:   23CSE101 (or 23cse101)               | Password: Password@123")
    print("Class:     CSE, Section: 1")
    print("------------------------\n")

if __name__ == '__main__':
    seed_database()
