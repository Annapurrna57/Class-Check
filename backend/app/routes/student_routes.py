from flask import Blueprint, request, jsonify, g, send_file
from app.database import db_session
from app.config import Config
from app.models import Assignment, Submission, Student
from app.utils.auth import roles_required
from app.utils.timezone import get_now_ist, format_ist_datetime, is_deadline_passed
from app.utils.files import save_uploaded_file, remove_stored_file

student_bp = Blueprint('student', __name__)

@student_bp.route('/dashboard', methods=['GET'])
@roles_required('student')
def get_student_dashboard():
    student = g.current_user.student_profile
    if not student:
        return jsonify({'error': 'Student profile not found.'}), 404

    # Fetch assignments strictly for the student's class and section
    assignments = db_session.query(Assignment).filter(
        Assignment.class_name == student.class_name,
        Assignment.section == student.section
    ).order_by(Assignment.deadline_iso.desc()).all()

    # Pre-fetch this student's submissions mapped by assignment_id
    submissions = db_session.query(Submission).filter(
        Submission.student_id == student.id
    ).all()
    sub_map = {sub.assignment_id: sub for sub in submissions}

    assignment_list = []
    for a in assignments:
        is_past = a.is_past_deadline()
        submission = sub_map.get(a.id)

        if submission:
            current_status = submission.verification_status
            sub_info = {
                'id': submission.id,
                'file_name': submission.file_name,
                'file_type': submission.file_type,
                'file_size_formatted': f"{round(submission.file_size / 1024, 1)} KB" if submission.file_size < 1024*1024 else f"{round(submission.file_size / (1024*1024), 2)} MB",
                'submitted_at': format_ist_datetime(submission.submitted_at),
                'verification_status': submission.verification_status,
                'remarks': submission.remarks if submission.verification_status == 'Needs Correction' else None,
                'verified_at': format_ist_datetime(submission.verified_at) if submission.verified_at else None
            }
        else:
            if is_past:
                current_status = 'Deadline Passed'
            else:
                current_status = 'Not Submitted'
            sub_info = None

        # Determine if student is allowed to upload/resubmit
        can_submit = not is_past and (submission is None or (a.allow_resubmission and submission.verification_status != 'Verified'))

        assignment_list.append({
            'id': a.id,
            'title': a.title,
            'subject': a.subject,
            'questions': a.questions,
            'class_name': a.class_name,
            'section': a.section,
            'professor_name': a.professor.professor_name if a.professor else 'Unknown',
            'deadline_date': a.deadline_date,
            'deadline_time': a.deadline_time,
            'deadline_formatted': format_ist_datetime(a.deadline_iso),
            'is_deadline_passed': is_past,
            'current_status': current_status,
            'can_submit': can_submit,
            'submission': sub_info
        })

    # Group assignments dynamically by subject
    subjects_dict = {}
    for a in assignment_list:
        subj = a['subject'].strip()
        if subj not in subjects_dict:
            subjects_dict[subj] = {
                'subject_name': subj,
                'total_assignments': 0,
                'submitted_count': 0,
                'pending_count': 0,
                'assignments': []
            }
        subjects_dict[subj]['total_assignments'] += 1
        if a['submission']:
            subjects_dict[subj]['submitted_count'] += 1
        else:
            subjects_dict[subj]['pending_count'] += 1
        subjects_dict[subj]['assignments'].append(a)

    return jsonify({
        'student': student.to_dict(),
        'assignments': assignment_list,
        'subjects': list(subjects_dict.values())
    }), 200


@student_bp.route('/assignments/<int:assignment_id>', methods=['GET'])
@roles_required('student')
def get_assignment_detail(assignment_id):
    student = g.current_user.student_profile
    if not student:
        return jsonify({'error': 'Student profile not found.'}), 404

    assignment = db_session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({'error': 'Assignment not found.'}), 404

    # Strict isolation check: student must belong to assignment's class & section
    if assignment.class_name != student.class_name or assignment.section != student.section:
        return jsonify({'error': 'Access denied: Assignment does not belong to your class or section.'}), 403

    submission = db_session.query(Submission).filter(
        Submission.assignment_id == assignment.id,
        Submission.student_id == student.id
    ).first()

    is_past = assignment.is_past_deadline()
    if submission:
        current_status = submission.verification_status
        sub_info = {
            'id': submission.id,
            'file_name': submission.file_name,
            'file_type': submission.file_type,
            'file_size_formatted': f"{round(submission.file_size / 1024, 1)} KB" if submission.file_size < 1024*1024 else f"{round(submission.file_size / (1024*1024), 2)} MB",
            'submitted_at': format_ist_datetime(submission.submitted_at),
            'verification_status': submission.verification_status,
            'remarks': submission.remarks,
            'verified_at': format_ist_datetime(submission.verified_at) if submission.verified_at else None
        }
    else:
        current_status = 'Deadline Passed' if is_past else 'Not Submitted'
        sub_info = None

    can_submit = not is_past and (submission is None or (assignment.allow_resubmission and submission.verification_status != 'Verified'))

    return jsonify({
        'assignment': {
            'id': assignment.id,
            'title': assignment.title,
            'subject': assignment.subject,
            'questions': assignment.questions,
            'class_name': assignment.class_name,
            'section': assignment.section,
            'professor_name': assignment.professor.professor_name if assignment.professor else 'Unknown',
            'deadline_date': assignment.deadline_date,
            'deadline_time': assignment.deadline_time,
            'deadline_formatted': format_ist_datetime(assignment.deadline_iso),
            'is_deadline_passed': is_past,
            'current_status': current_status,
            'can_submit': can_submit,
            'submission': sub_info
        }
    }), 200


@student_bp.route('/assignments/<int:assignment_id>/submit', methods=['POST'])
@roles_required('student')
def submit_assignment(assignment_id):
    student = g.current_user.student_profile
    if not student:
        return jsonify({'error': 'Student profile not found.'}), 404

    assignment = db_session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({'error': 'Assignment not found.'}), 404

    # Class & section check
    if assignment.class_name != student.class_name or assignment.section != student.section:
        return jsonify({'error': 'Access denied: Assignment does not belong to your class or section.'}), 403

    # CRITICAL: Server-side Strict Deadline Enforcement
    if assignment.is_past_deadline():
        return jsonify({
            'error': 'Submission Deadline Passed. You cannot submit or modify your assignment after the deadline.'
        }), 400

    # Check file in request
    if 'file' not in request.files:
        return jsonify({'error': 'No file was uploaded.'}), 400

    file = request.files['file']
    if not file or file.filename.strip() == '':
        return jsonify({'error': 'Please select a valid file to upload.'}), 400

    # Check if there is an existing submission
    existing_sub = db_session.query(Submission).filter(
        Submission.assignment_id == assignment.id,
        Submission.student_id == student.id
    ).first()

    if existing_sub:
        if not assignment.allow_resubmission:
            return jsonify({'error': 'Resubmissions are disabled for this assignment.'}), 400
        if existing_sub.verification_status == 'Verified':
            return jsonify({'error': 'Assignment has already been verified and cannot be resubmitted.'}), 400

    try:
        # Save file securely
        stored_filename, orig_filename, ext, file_size = save_uploaded_file(file, assignment.id, student.id)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to process file upload: {str(e)}'}), 500

    now_ist = get_now_ist()

    if existing_sub:
        # Remove old physical file
        remove_stored_file(existing_sub.stored_file_path)

        # Update record
        existing_sub.file_name = orig_filename
        existing_sub.stored_file_path = stored_filename
        existing_sub.file_type = ext
        existing_sub.file_size = file_size
        existing_sub.submitted_at = now_ist
        existing_sub.verification_status = 'Submitted - Pending Verification'
        existing_sub.remarks = None
        existing_sub.verified_by = None
        existing_sub.verified_at = None

        db_session.commit()
        return jsonify({
            'message': 'Assignment resubmitted successfully.',
            'submission': existing_sub.to_dict(include_student_info=False)
        }), 200
    else:
        # Create new submission record
        new_sub = Submission(
            assignment_id=assignment.id,
            student_id=student.id,
            file_name=orig_filename,
            stored_file_path=stored_filename,
            file_type=ext,
            file_size=file_size,
            submitted_at=now_ist,
            verification_status='Submitted - Pending Verification'
        )
        db_session.add(new_sub)
        db_session.commit()

        return jsonify({
            'message': 'Assignment submitted successfully.',
            'submission': new_sub.to_dict(include_student_info=False)
        }), 201


@student_bp.route('/submissions/<int:submission_id>/download', methods=['GET'])
@roles_required('student')
def download_own_submission(submission_id):
    student = g.current_user.student_profile
    if not student:
        return jsonify({'error': 'Student profile not found.'}), 404

    submission = db_session.get(Submission, submission_id)
    if not submission:
        return jsonify({'error': 'Submission record not found.'}), 404

    # Strict isolation: student can only download their own submission
    if submission.student_id != student.id:
        return jsonify({'error': 'Access denied: You can only download your own submissions.'}), 403

    file_path = (Config.UPLOAD_FOLDER / submission.stored_file_path).resolve()
    if not file_path.exists() or not file_path.is_file():
        return jsonify({
            'error': f'Submitted document "{submission.file_name}" is missing or unavailable on the server.'
        }), 404

    from app.utils.files import get_mimetype
    mimetype = get_mimetype(submission.file_name, submission.file_type)

    return send_file(
        file_path,
        as_attachment=True,
        download_name=submission.file_name,
        mimetype=mimetype
    )
