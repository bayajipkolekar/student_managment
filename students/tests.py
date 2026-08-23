"""
Automated tests for the Student Management System (Phase 20).

Run with:
    python manage.py test

Covers, per the spec's Phase 20 checklist:
  - Student creation, update, deletion
  - Login / authentication
  - Search
  - Attendance calculation
  - Marks calculation
  - Fee calculation
"""

import datetime
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Attendance, Course, Department, Fees, Marks, Student, Subject


def make_department_course_subject():
    """Shared helper: creates one Department -> Course -> Subject chain."""
    department = Department.objects.create(
        department_name='Computer Science', description='CS dept'
    )
    course = Course.objects.create(
        course_name='B.Tech CS', course_code='CS101', duration=4, department=department
    )
    subject = Subject.objects.create(
        subject_name='Database Systems', subject_code='CS201', course=course, semester=3
    )
    return department, course, subject


def make_student(department, course, student_id='CS2024001', **overrides):
    defaults = dict(
        student_id=student_id,
        first_name='Asha',
        last_name='Rao',
        email=f'{student_id.lower()}@example.com',
        phone='9876543210',
        date_of_birth=datetime.date(2005, 1, 1),
        gender='F',
        address='123 Main St',
        city='Hyderabad',
        state='Telangana',
        pincode='500001',
        course=course,
        department=department,
        admission_date=datetime.date(2024, 6, 1),
    )
    defaults.update(overrides)
    return Student.objects.create(**defaults)


# ---------------------------------------------------------------------------
# Student CRUD
# ---------------------------------------------------------------------------

class StudentCRUDTests(TestCase):
    def setUp(self):
        self.department, self.course, self.subject = make_department_course_subject()
        self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'Admin@12345')
        self.client = Client()
        self.client.login(username='admin', password='Admin@12345')

    def test_student_creation(self):
        student = make_student(self.department, self.course)
        self.assertEqual(Student.objects.count(), 1)
        self.assertEqual(student.full_name, 'Asha Rao')

    def test_student_update_via_view(self):
        student = make_student(self.department, self.course)
        url = reverse('student_edit', args=[student.pk])
        response = self.client.post(url, {
            'student_id': student.student_id,
            'first_name': 'Asha',
            'last_name': 'Reddy',  # changed
            'email': student.email,
            'phone': student.phone,
            'date_of_birth': student.date_of_birth,
            'gender': student.gender,
            'address': student.address,
            'city': student.city,
            'state': student.state,
            'pincode': student.pincode,
            'course': self.course.pk,
            'department': self.department.pk,
            'admission_date': student.admission_date,
        })
        self.assertEqual(response.status_code, 302)
        student.refresh_from_db()
        self.assertEqual(student.last_name, 'Reddy')

    def test_student_deletion_via_view(self):
        student = make_student(self.department, self.course)
        url = reverse('student_delete', args=[student.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Student.objects.count(), 0)

    def test_duplicate_student_id_rejected_by_form(self):
        make_student(self.department, self.course, student_id='CS2024001')
        url = reverse('student_add')
        response = self.client.post(url, {
            'student_id': 'CS2024001',  # duplicate
            'first_name': 'Other',
            'last_name': 'Student',
            'email': 'other@example.com',
            'phone': '9876500000',
            'date_of_birth': '2005-01-01',
            'gender': 'M',
            'address': 'Addr',
            'city': 'City',
            'state': 'State',
            'pincode': '500002',
            'course': self.course.pk,
            'department': self.department.pk,
            'admission_date': '2024-06-01',
        })
        # Form re-renders with an error, not a redirect
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already exists')
        self.assertEqual(Student.objects.count(), 1)


# ---------------------------------------------------------------------------
# Login / Authentication
# ---------------------------------------------------------------------------

class AuthenticationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'Admin@12345')
        self.client = Client()

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_login_success_redirects_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'admin', 'password': 'Admin@12345',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('dashboard'))

    def test_login_failure_shows_error(self):
        response = self.client.post(reverse('login'), {
            'username': 'admin', 'password': 'wrongpassword',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "match")

    def test_logout_blocks_further_access(self):
        self.client.login(username='admin', password='Admin@12345')
        self.client.post(reverse('logout'))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

class SearchTests(TestCase):
    def setUp(self):
        self.department, self.course, self.subject = make_department_course_subject()
        self.department2 = Department.objects.create(department_name='Mechanical', description='ME')
        self.course2 = Course.objects.create(
            course_name='B.Tech Mechanical', course_code='ME101', duration=4, department=self.department2
        )
        make_student(self.department, self.course, student_id='CS001', first_name='Asha', last_name='Rao')
        make_student(self.department, self.course, student_id='CS002', first_name='Ravi', last_name='Kumar')
        make_student(self.department2, self.course2, student_id='ME001', first_name='Priya', last_name='Singh')

        self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'Admin@12345')
        self.client = Client()
        self.client.login(username='admin', password='Admin@12345')

    def test_search_by_name_returns_only_match(self):
        response = self.client.get(reverse('student_list'), {'q': 'Ravi'})
        self.assertContains(response, 'CS002')
        self.assertNotContains(response, 'CS001')

    def test_filter_by_department(self):
        response = self.client.get(reverse('student_list'), {'department': self.department2.pk})
        self.assertContains(response, 'ME001')
        self.assertNotContains(response, 'CS001')
        self.assertNotContains(response, 'CS002')

    def test_search_with_no_matches(self):
        response = self.client.get(reverse('student_list'), {'q': 'doesnotexist'})
        self.assertContains(response, 'No students found')


# ---------------------------------------------------------------------------
# Attendance calculation
# ---------------------------------------------------------------------------

class AttendanceCalculationTests(TestCase):
    def setUp(self):
        self.department, self.course, self.subject = make_department_course_subject()
        self.student = make_student(self.department, self.course)

    def test_attendance_percentage_calculation(self):
        # 2 Present, 1 Absent -> 66.67%
        Attendance.objects.create(student=self.student, subject=self.subject, date=datetime.date(2024, 7, 1), status='Present')
        Attendance.objects.create(student=self.student, subject=self.subject, date=datetime.date(2024, 7, 2), status='Absent')
        Attendance.objects.create(student=self.student, subject=self.subject, date=datetime.date(2024, 7, 3), status='Present')

        records = self.student.attendance_records.all()
        total = records.count()
        present = records.filter(status='Present').count()
        percentage = round((present / total) * 100, 2)

        self.assertEqual(total, 3)
        self.assertEqual(present, 2)
        self.assertEqual(percentage, 66.67)

    def test_duplicate_attendance_same_day_rejected(self):
        Attendance.objects.create(student=self.student, subject=self.subject, date=datetime.date(2024, 7, 1), status='Present')
        with self.assertRaises(Exception):
            # unique_together on (student, subject, date) — DB-level constraint
            Attendance.objects.create(student=self.student, subject=self.subject, date=datetime.date(2024, 7, 1), status='Absent')


# ---------------------------------------------------------------------------
# Marks calculation
# ---------------------------------------------------------------------------

class MarksCalculationTests(TestCase):
    def setUp(self):
        self.department, self.course, self.subject = make_department_course_subject()
        self.student = make_student(self.department, self.course)

    def test_percentage_and_grade_properties(self):
        marks = Marks.objects.create(
            student=self.student, subject=self.subject, exam_type='Midterm',
            marks_obtained=Decimal('85'), total_marks=Decimal('100'),
            exam_date=datetime.date(2024, 8, 1),
        )
        self.assertEqual(marks.percentage, 85.0)
        self.assertEqual(marks.grade, 'A')

    def test_grade_boundaries(self):
        cases = [
            (95, 'A+'), (85, 'A'), (75, 'B+'), (65, 'B'),
            (55, 'C'), (45, 'D'), (30, 'F'),
        ]
        for score, expected_grade in cases:
            marks = Marks(
                student=self.student, subject=self.subject, exam_type='Quiz',
                marks_obtained=Decimal(str(score)), total_marks=Decimal('100'),
                exam_date=datetime.date(2024, 8, 1),
            )
            self.assertEqual(marks.grade, expected_grade, f'{score}% should be grade {expected_grade}')

    def test_marks_obtained_exceeding_total_rejected(self):
        marks = Marks(
            student=self.student, subject=self.subject, exam_type='Final',
            marks_obtained=Decimal('120'), total_marks=Decimal('100'),
            exam_date=datetime.date(2024, 8, 1),
        )
        with self.assertRaises(ValidationError):
            marks.full_clean()


# ---------------------------------------------------------------------------
# Fee calculation
# ---------------------------------------------------------------------------

class FeeCalculationTests(TestCase):
    def setUp(self):
        self.department, self.course, self.subject = make_department_course_subject()
        self.student = make_student(self.department, self.course)

    def test_remaining_amount_and_status_partial(self):
        fee = Fees.objects.create(
            student=self.student, total_fee=Decimal('50000'), paid_amount=Decimal('20000'),
            payment_date=datetime.date(2024, 6, 1),
        )
        self.assertEqual(fee.remaining_amount, Decimal('30000'))
        self.assertEqual(fee.payment_status, 'Partial')

    def test_status_becomes_paid_when_fully_paid(self):
        fee = Fees.objects.create(
            student=self.student, total_fee=Decimal('50000'), paid_amount=Decimal('50000'),
            payment_date=datetime.date(2024, 6, 1),
        )
        self.assertEqual(fee.remaining_amount, Decimal('0'))
        self.assertEqual(fee.payment_status, 'Paid')

    def test_status_pending_when_nothing_paid(self):
        fee = Fees.objects.create(
            student=self.student, total_fee=Decimal('50000'), paid_amount=Decimal('0'),
            payment_date=datetime.date(2024, 6, 1),
        )
        self.assertEqual(fee.payment_status, 'Pending')

    def test_paid_amount_exceeding_total_rejected(self):
        fee = Fees(
            student=self.student, total_fee=Decimal('10000'), paid_amount=Decimal('15000'),
            remaining_amount=Decimal('0'), payment_date=datetime.date(2024, 6, 1),
            payment_status='Paid',
        )
        with self.assertRaises(ValidationError):
            fee.full_clean()
