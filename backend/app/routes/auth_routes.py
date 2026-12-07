import re
from flask import Blueprint, request, jsonify, g
from app.database import db_session
from app.models import User, Student, Professor
from app.utils.auth import generate_token, jwt_required
from app.routes.common_routes import AVAILABLE_CLASSES, AVAILABLE_SECTIONS

auth_bp = Blueprint('auth', __name__)

def is_valid_email(email: str) -> bool:
    if not email:
        return False
    # Simple standard email regex
    pattern = r'^[^@\s]+@[^@\s]+\.[^@\s]+$'
    return bool(re.match(pattern, email.strip()))

@auth_bp.route('/student-register', methods=['POST'])
def student_register():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    roll_number = data.get('roll_number', '').strip().upper()
    email = data.get('email', '').strip().lower()
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')
    confirm_password = data.get('confirm_password', '')
    class_name = data.get('class_name', '').strip().upper()
    section = data.get('section', '').strip()

    # Validations
    if not all([name, roll_number, email, username, password, confirm_password, class_name, section]):
        return jsonify({'error': 'All fields are required. Please fill in all details.'}), 400

    if not is_valid_email(email):
        return jsonify({'error': 'Please enter a valid email address.'}), 400

    if password != confirm_password:
        return jsonify({'error': 'Passwords do not match. Please re-enter.'}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long.'}), 400

    if class_name not in AVAILABLE_CLASSES:
        return jsonify({'error': f'Invalid class selected. Allowed options: {", ".join(AVAILABLE_CLASSES)}'}), 400

    if section not in AVAILABLE_SECTIONS:
        return jsonify({'error': f'Invalid section selected. Allowed options: {", ".join(AVAILABLE_SECTIONS)}'}), 400

    # Uniqueness checks
    if db_session.query(User).filter(User.username.ilike(username)).first():
        return jsonify({'error': 'Username already exists. Please choose a different username.'}), 400

    if db_session.query(User).filter(User.email.ilike(email)).first():
        return jsonify({'error': 'Email address already registered. Please log in or use a different email.'}), 400

    if db_session.query(Student).filter(Student.roll_number.ilike(roll_number)).first():
        return jsonify({'error': 'Roll number already registered. Please check your roll number or log in.'}), 400

    try:
        user = User(
            username=username,
            email=email,
            name=name,
            role='student'
        )
        user.set_password(password)
        db_session.add(user)
        db_session.flush()

        student = Student(
            user_id=user.id,
            roll_number=roll_number,
            email=email,
            class_name=class_name,
            section=section,
            assigned_subjects="Database Management Systems, Java Programming, Python for Data Science"
        )
        db_session.add(student)
        db_session.commit()

        return jsonify({
            'message': 'Registration successful. You can now log in.',
            'user': user.to_dict()
        }), 201
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500


@auth_bp.route('/professor-register', methods=['POST'])
def professor_register():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    employee_id = data.get('employee_id', '').strip().upper()
    email = data.get('email', '').strip().lower()
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')
    confirm_password = data.get('confirm_password', '')
    department = data.get('department', '').strip() or 'Computer Science'

    # Validations
    if not all([name, employee_id, email, username, password, confirm_password]):
        return jsonify({'error': 'All fields are required. Please fill in all details.'}), 400

    if not is_valid_email(email):
        return jsonify({'error': 'Please enter a valid email address.'}), 400

    if password != confirm_password:
        return jsonify({'error': 'Passwords do not match. Please re-enter.'}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long.'}), 400

    # Uniqueness checks
    if db_session.query(User).filter(User.username.ilike(username)).first():
        return jsonify({'error': 'Username already exists. Please choose a different username.'}), 400

    if db_session.query(User).filter(User.email.ilike(email)).first():
        return jsonify({'error': 'Email address already registered. Please log in or use a different email.'}), 400

    if db_session.query(Professor).filter(Professor.employee_id.ilike(employee_id)).first():
        return jsonify({'error': 'Professor ID / Employee ID already registered.'}), 400

    try:
        user = User(
            username=username,
            email=email,
            name=name,
            role='professor'
        )
        user.set_password(password)
        db_session.add(user)
        db_session.flush()

        prof = Professor(
            user_id=user.id,
            employee_id=employee_id,
            professor_name=name,
            email=email,
            department=department
        )
        db_session.add(prof)
        db_session.commit()

        return jsonify({
            'message': 'Registration successful. You can now log in.',
            'user': user.to_dict()
        }), 201
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500


@auth_bp.route('/student-login', methods=['POST'])
def student_login():
    data = request.get_json() or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '')

    if not identifier or not password:
        return jsonify({'error': 'Please provide both your roll number/username/email and password.'}), 400

    # Look up by username, email, or roll_number
    user = db_session.query(User).filter(
        ((User.username.ilike(identifier)) | (User.email.ilike(identifier))) & (User.role == 'student')
    ).first()

    if not user:
        student = db_session.query(Student).filter(
            Student.roll_number.ilike(identifier)
        ).first()
        if student:
            user = student.user

    if not user or user.role != 'student':
        return jsonify({'error': 'Invalid username, roll number, or password.'}), 401

    if not user.check_password(password):
        return jsonify({'error': 'Invalid username, roll number, or password.'}), 401

    token = generate_token(user)
    return jsonify({
        'message': 'Login successful.',
        'token': token,
        'user': user.to_dict()
    }), 200


@auth_bp.route('/professor-login', methods=['POST'])
def professor_login():
    data = request.get_json() or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '')

    if not identifier or not password:
        return jsonify({'error': 'Please provide both username/email/employee ID and password.'}), 400

    # Look up by username, email, or employee_id
    user = db_session.query(User).filter(
        ((User.username.ilike(identifier)) | (User.email.ilike(identifier))) & (User.role == 'professor')
    ).first()

    if not user:
        prof = db_session.query(Professor).filter(
            (Professor.email.ilike(identifier)) | (Professor.employee_id.ilike(identifier))
        ).first()
        if prof:
            user = prof.user

    if not user or user.role != 'professor':
        return jsonify({'error': 'Invalid username, email, or password.'}), 401

    if not user.check_password(password):
        return jsonify({'error': 'Invalid username, email, or password.'}), 401

    token = generate_token(user)
    return jsonify({
        'message': 'Login successful.',
        'token': token,
        'user': user.to_dict()
    }), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required
def get_current_user_profile():
    return jsonify({
        'user': g.current_user.to_dict()
    }), 200
