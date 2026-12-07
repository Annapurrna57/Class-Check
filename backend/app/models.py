from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, UniqueConstraint
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash
from app.database import Base
from app.utils.timezone import get_now_ist, format_ist_datetime, is_deadline_passed

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(150), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # 'student' or 'professor'
    name = Column(String(150), nullable=False)
    created_at = Column(DateTime, default=get_now_ist)

    # Relationships
    student_profile = relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    professor_profile = relationship("Professor", back_populates="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'name': self.name,
            'created_at': format_ist_datetime(self.created_at) if self.created_at else None
        }
        if self.role == 'student' and self.student_profile:
            data['student_id'] = self.student_profile.id
            data['roll_number'] = self.student_profile.roll_number
            data['class_name'] = self.student_profile.class_name
            data['section'] = self.student_profile.section
            data['assigned_subjects'] = [s.strip() for s in self.student_profile.assigned_subjects.split(',')] if self.student_profile.assigned_subjects else []
        elif self.role == 'professor' and self.professor_profile:
            data['professor_id'] = self.professor_profile.id
            data['employee_id'] = self.professor_profile.employee_id
            data['professor_name'] = self.professor_profile.professor_name
            data['email'] = self.professor_profile.email or self.email
            data['department'] = self.professor_profile.department
        return data


class Student(Base):
    __tablename__ = 'students'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    roll_number = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(150), nullable=True)
    class_name = Column(String(50), nullable=False, index=True)
    section = Column(String(10), nullable=False, index=True)
    assigned_subjects = Column(Text, nullable=True)  # Comma-separated list

    # Relationships
    user = relationship("User", back_populates="student_profile")
    submissions = relationship("Submission", back_populates="student", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.user.name if self.user else None,
            'email': self.email or (self.user.email if self.user else None),
            'roll_number': self.roll_number,
            'class_name': self.class_name,
            'section': self.section,
            'assigned_subjects': [s.strip() for s in self.assigned_subjects.split(',')] if self.assigned_subjects else []
        }


class Professor(Base):
    __tablename__ = 'professors'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    employee_id = Column(String(50), unique=True, nullable=True, index=True)
    professor_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=True)
    department = Column(String(100), default='Computer Science')

    # Relationships
    user = relationship("User", back_populates="professor_profile")
    assignments = relationship("Assignment", back_populates="professor", cascade="all, delete-orphan")
    verified_submissions = relationship("Submission", back_populates="verifier")

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'employee_id': self.employee_id,
            'professor_name': self.professor_name,
            'email': self.email or (self.user.email if self.user else None),
            'department': self.department
        }


class Assignment(Base):
    __tablename__ = 'assignments'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    subject = Column(String(100), nullable=False)
    questions = Column(Text, nullable=False)
    class_name = Column(String(50), nullable=False, index=True)
    section = Column(String(10), nullable=False, index=True)
    professor_id = Column(Integer, ForeignKey('professors.id', ondelete='CASCADE'), nullable=False)
    deadline_date = Column(String(20), nullable=False)  # YYYY-MM-DD
    deadline_time = Column(String(20), nullable=False)  # HH:MM (24-hour)
    deadline_iso = Column(DateTime, nullable=False)     # Timezone-aware deadline
    allow_resubmission = Column(Boolean, default=True)
    created_at = Column(DateTime, default=get_now_ist)

    # Relationships
    professor = relationship("Professor", back_populates="assignments")
    submissions = relationship("Submission", back_populates="assignment", cascade="all, delete-orphan")

    def is_past_deadline(self) -> bool:
        return is_deadline_passed(self.deadline_iso)

    def to_dict(self, include_stats=False):
        data = {
            'id': self.id,
            'title': self.title,
            'subject': self.subject,
            'questions': self.questions,
            'class_name': self.class_name,
            'section': self.section,
            'professor_id': self.professor_id,
            'professor_name': self.professor.professor_name if self.professor else "Unknown",
            'deadline_date': self.deadline_date,
            'deadline_time': self.deadline_time,
            'deadline_formatted': format_ist_datetime(self.deadline_iso),
            'is_deadline_passed': self.is_past_deadline(),
            'allow_resubmission': self.allow_resubmission,
            'created_at': format_ist_datetime(self.created_at) if self.created_at else None
        }

        if include_stats:
            # Calculate live statistics from DB
            from app.models import Student
            from app.database import db_session

            # Total students enrolled in this assignment's class & section
            total_students = db_session.query(Student).filter(
                Student.class_name == self.class_name,
                Student.section == self.section
            ).count()

            # Submission counts
            submissions = self.submissions
            submitted_count = len(submissions)
            verified_count = sum(1 for s in submissions if s.verification_status == 'Verified')
            pending_count = sum(1 for s in submissions if s.verification_status in ('Submitted - Pending Verification', 'To Be Verified', 'Pending Verification'))
            correction_count = sum(1 for s in submissions if s.verification_status == 'Needs Correction')
            not_submitted_count = max(0, total_students - submitted_count)
            submission_percentage = round((submitted_count / total_students * 100), 1) if total_students > 0 else 0.0

            data['stats'] = {
                'total_students': total_students,
                'submitted': submitted_count,
                'verified': verified_count,
                'pending_verification': pending_count,
                'not_submitted': not_submitted_count,
                'needs_correction': correction_count,
                'submission_percentage': submission_percentage
            }

        return data


class Submission(Base):
    __tablename__ = 'submissions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    assignment_id = Column(Integer, ForeignKey('assignments.id', ondelete='CASCADE'), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)           # Original uploaded filename
    stored_file_path = Column(String(255), nullable=False)    # Secure filename inside backend/uploads/
    file_type = Column(String(50), nullable=False)            # e.g. 'pdf', 'docx', 'png'
    file_size = Column(Integer, nullable=False)               # bytes
    submitted_at = Column(DateTime, default=get_now_ist)
    verification_status = Column(String(50), default='Submitted - Pending Verification')
    verified_by = Column(Integer, ForeignKey('professors.id'), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    remarks = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint('assignment_id', 'student_id', name='uq_assignment_student_submission'),
    )

    # Relationships
    assignment = relationship("Assignment", back_populates="submissions")
    student = relationship("Student", back_populates="submissions")
    verifier = relationship("Professor", back_populates="verified_submissions")

    def to_dict(self, include_student_info=True):
        data = {
            'id': self.id,
            'assignment_id': self.assignment_id,
            'student_id': self.student_id,
            'file_name': self.file_name,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'file_size_formatted': f"{round(self.file_size / 1024, 1)} KB" if self.file_size < 1024 * 1024 else f"{round(self.file_size / (1024 * 1024), 2)} MB",
            'submitted_at': format_ist_datetime(self.submitted_at),
            'verification_status': self.verification_status,
            'verified_by': self.verified_by,
            'verified_by_name': self.verifier.professor_name if self.verifier else None,
            'verified_at': format_ist_datetime(self.verified_at) if self.verified_at else None,
            'remarks': self.remarks
        }
        if include_student_info and self.student:
            data['student_name'] = self.student.user.name if self.student.user else "Unknown"
            data['roll_number'] = self.student.roll_number
            data['class_name'] = self.student.class_name
            data['section'] = self.student.section

        return data
