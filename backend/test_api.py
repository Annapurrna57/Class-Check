import io
import os
from pathlib import Path
from app import create_app
from app.database import db_session
from app.models import Assignment, Submission, Student, Professor, User
from app.utils.timezone import get_now_ist
from seed import seed_database

def run_all_tests():
    print("==================================================")
    print("ClassCheck Comprehensive Quality Verification Suite")
    print("==================================================")

    # Re-seed to fresh known state
    seed_database(reset_all=True)

    app = create_app()
    client = app.test_client()

    # -------------------------------------------------------------------------
    # 1. Test Demo Accounts & Database Initialization
    # -------------------------------------------------------------------------
    print("\n--- 1. Testing Demo Accounts Constraints ---")
    total_students = db_session.query(Student).count()
    total_professors = db_session.query(Professor).count()
    total_student_users = db_session.query(User).filter_by(role='student').count()
    total_professor_users = db_session.query(User).filter_by(role='professor').count()

    total_assignments = db_session.query(Assignment).count()
    print(f"Total Student profiles in DB: {total_students}")
    print(f"Total Professor profiles in DB: {total_professors}")
    print(f"Total Assignments in DB: {total_assignments}")
    assert total_students == 1, f"Expected exactly 1 student, found {total_students}"
    assert total_professors == 1, f"Expected exactly 1 professor, found {total_professors}"
    assert total_student_users == 1, f"Expected exactly 1 student user, found {total_student_users}"
    assert total_professor_users == 1, f"Expected exactly 1 professor user, found {total_professor_users}"
    assert total_assignments == 1, f"Expected exactly 1 sample assignment, found {total_assignments}"
    print("[PASS] Exactly ONE Student, ONE Professor, and ONE sample Assignment exist.")

    # -------------------------------------------------------------------------
    # 2. Test Demo Student Login & Professor Login
    # -------------------------------------------------------------------------
    print("\n--- 2. Testing Authentication of Demo Accounts ---")
    # Student login via Roll Number
    res = client.post('/api/auth/student-login', json={'identifier': '23CSE101', 'password': 'Password@123'})
    assert res.status_code == 200, f"Student login failed: {res.get_data(as_text=True)}"
    student_token = res.get_json()['token']
    student_headers = {'Authorization': f'Bearer {student_token}'}
    print("[PASS] Student Login via Roll Number (23CSE101) passed.")

    # Student login via Email
    res = client.post('/api/auth/student-login', json={'identifier': 'rahul@college.edu', 'password': 'Password@123'})
    assert res.status_code == 200, f"Student login via email failed: {res.get_data(as_text=True)}"
    print("[PASS] Student Login via Email (rahul@college.edu) passed.")

    # Professor login via Username
    res = client.post('/api/auth/professor-login', json={'identifier': 'prof.sharma', 'password': 'Password@123'})
    assert res.status_code == 200, f"Professor login failed: {res.get_data(as_text=True)}"
    prof_token = res.get_json()['token']
    prof_headers = {'Authorization': f'Bearer {prof_token}'}
    print("[PASS] Professor Login via Username (prof.sharma) passed.")

    # Professor login via Employee ID
    res = client.post('/api/auth/professor-login', json={'identifier': 'EMP101', 'password': 'Password@123'})
    assert res.status_code == 200, f"Professor login via employee_id failed: {res.get_data(as_text=True)}"
    print("[PASS] Professor Login via Employee ID (EMP101) passed.")

    # -------------------------------------------------------------------------
    # 3. Test Student Registration & Duplicate Validations
    # -------------------------------------------------------------------------
    print("\n--- 3. Testing Student Registration System ---")
    new_student_payload = {
        'name': 'Priya Nair',
        'roll_number': '23ECE201',
        'email': 'priya.nair@college.edu',
        'username': 'priya.ece',
        'password': 'SecurePassword@123',
        'confirm_password': 'SecurePassword@123',
        'class_name': 'ECE',
        'section': '2'
    }

    # Successful registration
    res = client.post('/api/auth/student-register', json=new_student_payload)
    assert res.status_code == 201, f"Student registration failed: {res.get_data(as_text=True)}"
    print("[PASS] New student (Priya Nair, 23ECE201, ECE-2) registered successfully.")

    # Duplicate roll number rejection
    dup_roll_payload = {**new_student_payload, 'username': 'priya2', 'email': 'priya2@college.edu'}
    res = client.post('/api/auth/student-register', json=dup_roll_payload)
    assert res.status_code == 400
    assert 'Roll number already registered' in res.get_json()['error']
    print("[PASS] Duplicate student roll number rejected correctly.")

    # Duplicate username rejection
    dup_user_payload = {**new_student_payload, 'roll_number': '23ECE202', 'email': 'priya3@college.edu'}
    res = client.post('/api/auth/student-register', json=dup_user_payload)
    assert res.status_code == 400
    assert 'Username already exists' in res.get_json()['error']
    print("[PASS] Duplicate student username rejected correctly.")

    # Log in as newly registered student
    res = client.post('/api/auth/student-login', json={'identifier': '23ECE201', 'password': 'SecurePassword@123'})
    assert res.status_code == 200
    priya_token = res.get_json()['token']
    priya_headers = {'Authorization': f'Bearer {priya_token}'}
    print("[PASS] Newly registered student logged in successfully with custom credentials.")

    # -------------------------------------------------------------------------
    # 4. Test Professor Registration & Duplicate Validations
    # -------------------------------------------------------------------------
    print("\n--- 4. Testing Professor Registration System ---")
    new_prof_payload = {
        'name': 'Dr. Kavita Reddy',
        'employee_id': 'EMP205',
        'email': 'kavita.reddy@college.edu',
        'username': 'dr.kavita',
        'department': 'Electronics & Communication',
        'password': 'FacultySecret@123',
        'confirm_password': 'FacultySecret@123'
    }

    # Successful registration
    res = client.post('/api/auth/professor-register', json=new_prof_payload)
    assert res.status_code == 201, f"Professor registration failed: {res.get_data(as_text=True)}"
    print("[PASS] New professor (Dr. Kavita Reddy, EMP205) registered successfully.")

    # Duplicate employee_id rejection
    dup_emp_payload = {**new_prof_payload, 'username': 'kavita2', 'email': 'kavita2@college.edu'}
    res = client.post('/api/auth/professor-register', json=dup_emp_payload)
    assert res.status_code == 400
    assert 'Employee ID already registered' in res.get_json()['error']
    print("[PASS] Duplicate professor employee ID rejected correctly.")

    # Log in as newly registered professor
    res = client.post('/api/auth/professor-login', json={'identifier': 'EMP205', 'password': 'FacultySecret@123'})
    assert res.status_code == 200
    kavita_token = res.get_json()['token']
    kavita_headers = {'Authorization': f'Bearer {kavita_token}'}
    print("[PASS] Newly registered professor logged in successfully with custom credentials.")

    # -------------------------------------------------------------------------
    # 5. Test Student Portal – Subject Grouping Feature with ONE Sample Assignment
    # -------------------------------------------------------------------------
    print("\n--- 5. Testing Student Subject Grouping (Single Sample Assignment) ---")
    # Rahul Verma is enrolled in CSE, Section 1
    res = client.get('/api/student/dashboard', headers=student_headers)
    assert res.status_code == 200
    dash_data = res.get_json()
    subjects = dash_data.get('subjects', [])
    assert len(subjects) == 1, f"Expected exactly 1 subject from single sample assignment, found {len(subjects)}"

    dbms_sub = subjects[0]
    assert dbms_sub['subject_name'] == "Database Management Systems"
    assert dbms_sub['total_assignments'] == 1, f"Expected 1 DBMS assignment, got {dbms_sub['total_assignments']}"
    assert dbms_sub['submitted_count'] == 1, f"Expected 1 DBMS submission, got {dbms_sub['submitted_count']}"
    assert dbms_sub['pending_count'] == 0, f"Expected 0 pending DBMS assignments, got {dbms_sub['pending_count']}"
    print("[PASS] Subject cards grouping correctly displays single sample assignment.")

    # -------------------------------------------------------------------------
    # 6. Test Class & Section Isolation
    # -------------------------------------------------------------------------
    print("\n--- 6. Testing Class & Section Isolation ---")
    # Priya Nair is in ECE, Section 2.
    # The seeded assignments are strictly for Class: CSE, Section: 1.
    res = client.get('/api/student/dashboard', headers=priya_headers)
    assert res.status_code == 200
    priya_dash = res.get_json()
    assert len(priya_dash.get('assignments', [])) == 0, "Priya (ECE-2) must not see CSE-1 assignments"
    assert len(priya_dash.get('subjects', [])) == 0, "Priya (ECE-2) must not see CSE-1 subject groups"
    print("[PASS] Class & Section filtering strictly isolates coursework between different classes/sections.")

    # -------------------------------------------------------------------------
    # 7. Test Available Classes & Sections Endpoint
    # -------------------------------------------------------------------------
    print("\n--- 7. Testing Available Classes and Sections API ---")
    res = client.get('/api/common/classes')
    assert res.status_code == 200
    classes_data = res.get_json()
    class_names = classes_data['classes']
    assert class_names == ['CSE', 'ECE', 'EEE', 'CSM'], f"Expected CSE, ECE, EEE, CSM, got {class_names}"
    assert classes_data['sections'] == ['1', '2', '3', '4'], f"Expected sections 1, 2, 3, 4, got {classes_data['sections']}"
    for c in classes_data['class_sections']:
        assert c['sections'] == ['1', '2', '3', '4']
    print("[PASS] Canonical Classes (CSE, ECE, EEE, CSM) and Sections (1, 2, 3, 4) verified.")

    # -------------------------------------------------------------------------
    # 8. Test Student Document Download (Both Header & Query Param)
    # -------------------------------------------------------------------------
    print("\n--- 8. Testing Student Document Download ---")
    sub1 = db_session.query(Submission).first()
    assert sub1 is not None, "Submission record should exist from seed"

    # Test download via Authorization Header
    res = client.get(f'/api/student/submissions/{sub1.id}/download', headers=student_headers)
    assert res.status_code == 200, f"Student download with header failed: {res.status_code}"
    assert res.content_type == 'application/pdf', f"Expected application/pdf, got {res.content_type}"
    assert len(res.data) > 0, "Downloaded file content should not be empty"
    print("[PASS] Student download with Bearer token passed.")

    # Test download via Query Parameter ?token=
    res = client.get(f'/api/student/submissions/{sub1.id}/download?token={student_token}')
    assert res.status_code == 200, f"Student download with query token failed: {res.status_code}"
    assert res.content_type == 'application/pdf', f"Expected application/pdf, got {res.content_type}"
    assert len(res.data) > 0
    print("[PASS] Student download via browser query parameter (?token=) passed.")

    # -------------------------------------------------------------------------
    # 9. Test Professor Document Download (Both Header & Query Param)
    # -------------------------------------------------------------------------
    print("\n--- 9. Testing Professor Document Download ---")
    res = client.get(f'/api/professor/submissions/{sub1.id}/file', headers=prof_headers)
    assert res.status_code == 200, f"Professor download with header failed: {res.status_code}"
    assert res.content_type == 'application/pdf', f"Expected application/pdf, got {res.content_type}"
    assert len(res.data) > 0
    print("[PASS] Professor download with Bearer token passed.")

    res = client.get(f'/api/professor/submissions/{sub1.id}/file?token={prof_token}')
    assert res.status_code == 200, f"Professor download with query token failed: {res.status_code}"
    assert res.content_type == 'application/pdf', f"Expected application/pdf, got {res.content_type}"
    assert len(res.data) > 0
    print("[PASS] Professor download via browser query parameter (?token=) passed.")

    # -------------------------------------------------------------------------
    # 10. Test Multi-format File Submission
    # -------------------------------------------------------------------------
    print("\n--- 10. Testing Assignment Submission with Various Extensions ---")
    assign_dbms1 = db_session.query(Assignment).first()
    assert assign_dbms1 is not None
    assign_id = assign_dbms1.id

    test_extensions = [
        ("JavaProducerConsumer.docx", b"PK\x03\x04Mock DOCX binary stream", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("ThreadExecutionLog.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRMock PNG binary", "image/png"),
        ("LabReport.pdf", b"%PDF-1.4 Mock PDF content for test", "application/pdf")
    ]

    for fname, fbytes, expected_mimetype in test_extensions:
        file_obj = (io.BytesIO(fbytes), fname)
        res = client.post(
            f'/api/student/assignments/{assign_id}/submit',
            data={'file': file_obj},
            headers=student_headers,
            content_type='multipart/form-data'
        )
        assert res.status_code in (200, 201), f"Upload failed for {fname}: {res.get_data(as_text=True)}"
        sub_id = res.get_json()['submission']['id']

        # Verify student can download the exact file back with correct mimetype
        dl_res = client.get(f'/api/student/submissions/{sub_id}/download', headers=student_headers)
        assert dl_res.status_code == 200
        assert dl_res.content_type == expected_mimetype, f"Expected {expected_mimetype}, got {dl_res.content_type}"
        assert dl_res.data == fbytes
        print(f"[PASS] Successfully submitted and downloaded {fname} (MIME: {expected_mimetype}).")

    # -------------------------------------------------------------------------
    # 11. Test Manage Submissions Verification & Correction Workflow
    # -------------------------------------------------------------------------
    print("\n--- 11. Testing Verification & Correction Workflow ---")
    assign_dbms1 = db_session.query(Assignment).filter(
        Assignment.title.like("%Relational Schema Normalization%")
    ).first()
    res = client.get(f'/api/professor/assignments/{assign_dbms1.id}', headers=prof_headers)
    assert res.status_code == 200
    student_table = res.get_json()['student_table']
    assert len(student_table) == 1
    row = student_table[0]
    assert row['submission_status'] == 'Submitted'
    assert row['verification_status'] == 'Submitted - Pending Verification'
    sub_id = row['submission_id']

    # Action: Professor clicks "Verify"
    res = client.post(f'/api/professor/submissions/{sub_id}/verify', headers=prof_headers)
    assert res.status_code == 200
    res_data = res.get_json()
    assert res_data['submission']['verification_status'] == 'Verified'
    assert res_data['updated_stats']['verified'] == 1
    assert res_data['updated_stats']['pending_verification'] == 0
    print("[PASS] Submission verified: updated status to Verified and refreshed stats.")

    # Action: Professor clicks "Needs Correction"
    res = client.post(
        f'/api/professor/submissions/{sub_id}/needs-correction',
        json={'remarks': 'Please explain dependency preservation step in detail.'},
        headers=prof_headers
    )
    assert res.status_code == 200
    res_data = res.get_json()
    assert res_data['submission']['verification_status'] == 'Needs Correction'
    assert res_data['submission']['remarks'] == 'Please explain dependency preservation step in detail.'
    assert res_data['updated_stats']['needs_correction'] == 1
    print("[PASS] Needs Correction: remarks saved and updated in DB.")

    # -------------------------------------------------------------------------
    # 12. Test Role-Based Privacy & Authorization
    # -------------------------------------------------------------------------
    print("\n--- 12. Testing Role Security & Unauthorized Access ---")
    res = client.get('/api/professor/dashboard', headers=student_headers)
    assert res.status_code == 403, f"Expected 403, got {res.status_code}"
    res = client.get('/api/student/dashboard', headers=prof_headers)
    assert res.status_code == 403, f"Expected 403, got {res.status_code}"
    print("[PASS] Role-based access control strictly enforced.")

    print("\n==================================================")
    print("ALL 12 TESTS EXECUTED AND PASSED WITH 100% SUCCESS!")
    print("==================================================\n")

if __name__ == '__main__':
    run_all_tests()
