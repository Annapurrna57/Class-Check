from flask import Blueprint, request, jsonify, g, send_file
from app.database import db_session
from app.config import Config
from app.models import Assignment, Submission, Student, Professor
from app.utils.auth import roles_required
from app.utils.timezone import parse_ist_deadline, get_now_ist, format_ist_datetime, is_deadline_passed

professor_bp = Blueprint('professor', __name__)

@professor_bp.route('/dashboard', methods=['GET'])
@roles_required('professor')
def get_professor_dashboard():
    professor = g.current_user.professor_profile
    if not professor:
        return jsonify({'error': 'Professor profile not found.'}), 404

    # Get all assignments created by this professor
    assignments = db_session.query(Assignment).filter(
        Assignment.professor_id == professor.id
    ).order_by(Assignment.created_at.desc()).all()

    assignment_list = [a.to_dict(include_stats=True) for a in assignments]

    # Global summary statistics across this professor's assignments
    total_assignments = len(assignments)
    total_submissions_received = sum(a['stats']['submitted'] for a in assignment_list)
    total_verified = sum(a['stats']['verified'] for a in assignment_list)
    total_pending = sum(a['stats']['pending_verification'] for a in assignment_list)
    total_needs_correction = sum(a['stats']['needs_correction'] for a in assignment_list)

    return jsonify({
        'professor': professor.to_dict(),
        'overview_stats': {
            'total_assignments': total_assignments,
            'total_submissions': total_submissions_received,
            'total_verified': total_verified,
            'total_pending': total_pending,
            'total_needs_correction': total_needs_correction
        },
        'assignments': assignment_list
    }), 200


@professor_bp.route('/assignments', methods=['POST'])
@roles_required('professor')
def create_assignment():
    professor = g.current_user.professor_profile
    if not professor:
        return jsonify({'error': 'Professor profile not found.'}), 404

    data = request.get_json() or {}
    title = data.get('title', '').strip()
    subject = data.get('subject', '').strip()
    questions = data.get('questions', '').strip()
    class_name = data.get('class_name', '').strip()
    section = data.get('section', '').strip()
    deadline_date = data.get('deadline_date', '').strip()
    deadline_time = data.get('deadline_time', '').strip()

    # Field validations
    if not all([title, subject, questions, class_name, section, deadline_date, deadline_time]):
        return jsonify({'error': 'All fields are required. Please fill in all details.'}), 400

    try:
        deadline_iso = parse_ist_deadline(deadline_date, deadline_time)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    # Ensure deadline is in the future
    now_ist = get_now_ist()
    if deadline_iso <= now_ist:
        return jsonify({'error': 'Submission deadline must be a future date and time in IST.'}), 400

    # Create assignment
    assignment = Assignment(
        title=title,
        subject=subject,
        questions=questions,
        class_name=class_name,
        section=section,
        professor_id=professor.id,
        deadline_date=deadline_date,
        deadline_time=deadline_time,
        deadline_iso=deadline_iso,
        allow_resubmission=True,
        created_at=now_ist
    )

    db_session.add(assignment)
    db_session.commit()

    return jsonify({
        'message': 'Assignment created and published successfully.',
        'assignment': assignment.to_dict(include_stats=True)
    }), 201


@professor_bp.route('/assignments/<int:assignment_id>', methods=['GET'])
@roles_required('professor')
def get_assignment_management(assignment_id):
    professor = g.current_user.professor_profile
    assignment = db_session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({'error': 'Assignment not found.'}), 404

    # Permission check: professor can manage their own assignments
    if assignment.professor_id != professor.id:
        return jsonify({'error': 'Access denied: You are not authorized to manage this assignment.'}), 403

    # Fetch all students in the targeted class and section
    students = db_session.query(Student).filter(
        Student.class_name == assignment.class_name,
        Student.section == assignment.section
    ).order_by(Student.roll_number.asc()).all()

    # Fetch all submissions for this assignment
    submissions = db_session.query(Submission).filter(
        Submission.assignment_id == assignment.id
    ).all()
    sub_map = {sub.student_id: sub for sub in submissions}

    is_past = assignment.is_past_deadline()

    # Build student submission table rows
    student_table = []
    for stud in students:
        sub = sub_map.get(stud.id)
        if sub:
            row = {
                'student_id': stud.id,
                'roll_number': stud.roll_number,
                'student_name': stud.user.name if stud.user else "Unknown",
                'submission_id': sub.id,
                'submission_status': 'Submitted',
                'file_name': sub.file_name,
                'file_type': sub.file_type,
                'file_size_formatted': f"{round(sub.file_size / 1024, 1)} KB" if sub.file_size < 1024*1024 else f"{round(sub.file_size / (1024*1024), 2)} MB",
                'submitted_at': format_ist_datetime(sub.submitted_at),
                'verification_status': sub.verification_status,
                'verified_by': sub.verifier.professor_name if sub.verifier else None,
                'verified_at': format_ist_datetime(sub.verified_at) if sub.verified_at else None,
                'remarks': sub.remarks
            }
        else:
            row = {
                'student_id': stud.id,
                'roll_number': stud.roll_number,
                'student_name': stud.user.name if stud.user else "Unknown",
                'submission_id': None,
                'submission_status': 'Deadline Passed' if is_past else 'Not Submitted',
                'file_name': None,
                'file_type': None,
                'file_size_formatted': None,
                'submitted_at': None,
                'verification_status': 'Not Submitted',
                'verified_by': None,
                'verified_at': None,
                'remarks': None
            }
        student_table.append(row)

    assignment_data = assignment.to_dict(include_stats=True)

    return jsonify({
        'assignment': assignment_data,
        'student_table': student_table
    }), 200


@professor_bp.route('/assignments/<int:assignment_id>', methods=['PUT'])
@roles_required('professor')
def update_assignment(assignment_id):
    professor = g.current_user.professor_profile
    assignment = db_session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({'error': 'Assignment not found.'}), 404

    if assignment.professor_id != professor.id:
        return jsonify({'error': 'Access denied: You are not authorized to edit this assignment.'}), 403

    if assignment.is_past_deadline():
        return jsonify({'error': 'Cannot edit assignment details after the submission deadline has passed.'}), 400

    data = request.get_json() or {}
    title = data.get('title', '').strip()
    subject = data.get('subject', '').strip()
    questions = data.get('questions', '').strip()
    deadline_date = data.get('deadline_date', '').strip()
    deadline_time = data.get('deadline_time', '').strip()

    if title:
        assignment.title = title
    if subject:
        assignment.subject = subject
    if questions:
        assignment.questions = questions

    if deadline_date and deadline_time:
        try:
            deadline_iso = parse_ist_deadline(deadline_date, deadline_time)
            if deadline_iso <= get_now_ist():
                return jsonify({'error': 'Updated deadline must be in the future.'}), 400
            assignment.deadline_date = deadline_date
            assignment.deadline_time = deadline_time
            assignment.deadline_iso = deadline_iso
        except ValueError as e:
            return jsonify({'error': str(e)}), 400

    db_session.commit()
    return jsonify({
        'message': 'Assignment updated successfully.',
        'assignment': assignment.to_dict(include_stats=True)
    }), 200


@professor_bp.route('/submissions/<int:submission_id>/verify', methods=['POST'])
@roles_required('professor')
def verify_submission(submission_id):
    professor = g.current_user.professor_profile
    submission = db_session.get(Submission, submission_id)
    if not submission:
        return jsonify({'error': 'Submission record not found.'}), 404

    # Verify authorization: submission belongs to an assignment created by this professor
    if submission.assignment.professor_id != professor.id:
        return jsonify({'error': 'Access denied: You cannot verify submissions for other professors\' assignments.'}), 403

    submission.verification_status = 'Verified'
    submission.verified_by = professor.id
    submission.verified_at = get_now_ist()
    submission.remarks = None  # Clear any previous correction remarks

    db_session.commit()

    # Re-calculate statistics for the assignment
    updated_stats = submission.assignment.to_dict(include_stats=True)['stats']

    return jsonify({
        'message': f'Assignment for {submission.student.user.name} marked as Verified.',
        'submission': submission.to_dict(include_student_info=True),
        'updated_stats': updated_stats
    }), 200


@professor_bp.route('/submissions/<int:submission_id>/needs-correction', methods=['POST'])
@roles_required('professor')
def mark_needs_correction(submission_id):
    professor = g.current_user.professor_profile
    submission = db_session.get(Submission, submission_id)
    if not submission:
        return jsonify({'error': 'Submission record not found.'}), 404

    if submission.assignment.professor_id != professor.id:
        return jsonify({'error': 'Access denied: You cannot modify submissions for other professors\' assignments.'}), 403

    data = request.get_json() or {}
    remarks = data.get('remarks', '').strip()
    if not remarks:
        return jsonify({'error': 'Please enter correction remarks for the student.'}), 400

    submission.verification_status = 'Needs Correction'
    submission.verified_by = professor.id
    submission.verified_at = get_now_ist()
    submission.remarks = remarks

    db_session.commit()

    updated_stats = submission.assignment.to_dict(include_stats=True)['stats']

    return jsonify({
        'message': f'Assignment for {submission.student.user.name} marked as Needs Correction.',
        'submission': submission.to_dict(include_student_info=True),
        'updated_stats': updated_stats
    }), 200


@professor_bp.route('/submissions/<int:submission_id>/file', methods=['GET'])
@roles_required('professor')
def download_submission_file(submission_id):
    professor = g.current_user.professor_profile
    if not professor:
        return jsonify({'error': 'Professor profile not found.'}), 404

    submission = db_session.get(Submission, submission_id)
    if not submission:
        return jsonify({'error': 'Submission record not found.'}), 404

    if submission.assignment.professor_id != professor.id:
        return jsonify({'error': 'Access denied: You cannot view files for this assignment.'}), 403

    file_path = (Config.UPLOAD_FOLDER / submission.stored_file_path).resolve()
    if not file_path.exists() or not file_path.is_file():
        return jsonify({
            'error': f'Uploaded document "{submission.file_name}" is missing or unavailable on disk.'
        }), 404

    from app.utils.files import get_mimetype
    mimetype = get_mimetype(submission.file_name, submission.file_type)

    return send_file(
        file_path,
        as_attachment=True,
        download_name=submission.file_name,
        mimetype=mimetype
    )
