"""
Views for the students app.

This file is built up phase by phase:
  Phase 7  -> foundation: imports, home/dashboard entry points
  Phase 10 -> login/logout views
  Phase 11 -> Student CRUD views
  Phase 12 -> search & filtering (added onto the Student list view)
  Phase 13 -> Department & Course CRUD views
  Phase 14 -> Subject CRUD views
  Phase 15 -> Attendance CRUD views
  Phase 16 -> Marks CRUD views
  Phase 17 -> Fees CRUD views
  Phase 18 -> full Dashboard statistics/charts

Keeping everything in one views.py works well for a project this size;
if it grows further, it could be split into views/student.py,
views/attendance.py, etc. with an views/__init__.py that re-exports them.
"""

from decimal import Decimal

from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import AttendanceForm, CourseForm, DepartmentForm, FeesForm, MarksForm, StudentForm, SubjectForm
from .models import Attendance, Course, Department, Fees, Marks, Student, Subject


def home(request):
    """
    Root URL ('/'). Sends everyone to the dashboard, which itself decides
    what to show based on whether the user is logged in (handled once
    authentication is wired up in Phase 10).
    """
    return redirect('dashboard')


@login_required
def dashboard(request):
    """
    Main landing page after login. Shows summary stat cards plus three
    charts (students by department, attendance breakdown, fee status
    breakdown), rendered client-side with Chart.js from data computed
    here using Django ORM aggregation.
    """
    total_students = Student.objects.count()
    total_courses = Course.objects.count()
    total_departments = Department.objects.count()
    total_subjects = Subject.objects.count()

    today = date.today()
    present_today = Attendance.objects.filter(date=today, status='Present').count()
    absent_today = Attendance.objects.filter(date=today, status='Absent').count()

    pending_fees_count = Fees.objects.filter(payment_status__in=['Pending', 'Partial']).count()

    # Chart 1: Students by Department — Count('students') uses the
    # related_name set on Student.department (Phase 3) to count, per
    # department, how many students point back to it — one query,
    # no Python-side looping.
    dept_rows = (
        Department.objects.annotate(student_count=Count('students'))
        .values('department_name', 'student_count')
        .order_by('-student_count')
    )
    dept_labels = [row['department_name'] for row in dept_rows]
    dept_counts = [row['student_count'] for row in dept_rows]

    # Chart 2: overall Attendance breakdown (all-time, not just today)
    total_present = Attendance.objects.filter(status='Present').count()
    total_absent = Attendance.objects.filter(status='Absent').count()

    # Chart 3: Fee status breakdown
    fee_rows = Fees.objects.values('payment_status').annotate(count=Count('fee_id'))
    fee_status_map = {row['payment_status']: row['count'] for row in fee_rows}
    fee_labels = ['Paid', 'Partial', 'Pending']
    fee_counts = [fee_status_map.get(label, 0) for label in fee_labels]
    fee_has_data = any(fee_counts)

    context = {
        'total_students': total_students,
        'total_courses': total_courses,
        'total_departments': total_departments,
        'total_subjects': total_subjects,
        'present_today': present_today,
        'absent_today': absent_today,
        'pending_fees_count': pending_fees_count,
        'dept_labels': dept_labels,
        'dept_counts': dept_counts,
        'total_present': total_present,
        'total_absent': total_absent,
        'fee_labels': fee_labels,
        'fee_counts': fee_counts,
        'fee_has_data': fee_has_data,
    }
    return render(request, 'dashboard.html', context)


# ---------------------------------------------------------------------------
# Student CRUD (Phase 11)
# ---------------------------------------------------------------------------

@login_required
def student_list(request):
    """
    Lists all students in a paginated table, with search and filtering.

    Search (?q=...) checks Student ID, First Name, Last Name, Email,
    Phone, Course name, and Department name using Q() objects, so a
    single search box can match any of these fields with one query.

    Filters (?department=, ?course=, ?gender=, ?admission_date=) are
    plain GET parameters, applied on top of the search, and combine
    naturally since each .filter() call narrows the queryset further.
    """
    students = Student.objects.select_related('course', 'department').all()

    query = request.GET.get('q', '').strip()
    if query:
        # Q() lets us OR several field lookups together in one query,
        # instead of running 7 separate queries and merging results.
        students = students.filter(
            Q(student_id__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(course__course_name__icontains=query)
            | Q(department__department_name__icontains=query)
        )

    department_id = request.GET.get('department', '')
    if department_id:
        students = students.filter(department_id=department_id)

    course_id = request.GET.get('course', '')
    if course_id:
        students = students.filter(course_id=course_id)

    gender = request.GET.get('gender', '')
    if gender:
        students = students.filter(gender=gender)

    admission_date = request.GET.get('admission_date', '')
    if admission_date:
        students = students.filter(admission_date=admission_date)

    paginator = Paginator(students, 10)  # 10 students per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Preserve all current search/filter params (except 'page') so
    # pagination links don't silently drop the active search/filters.
    querystring = request.GET.copy()
    querystring.pop('page', None)

    context = {
        'page_obj': page_obj,
        'departments': Department.objects.all(),
        'courses': Course.objects.all(),
        'query': query,
        'selected_department': department_id,
        'selected_course': course_id,
        'selected_gender': gender,
        'selected_admission_date': admission_date,
        'querystring': querystring.urlencode(),
    }
    return render(request, 'students/student_list.html', context)


@login_required
def student_add(request):
    """Create a new student."""
    if request.method == 'POST':
        # request.FILES is required alongside request.POST because the
        # form includes an ImageField (profile_photo).
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save()
            messages.success(request, f'Student "{student.full_name}" added successfully.')
            return redirect('student_list')
    else:
        form = StudentForm()

    return render(request, 'students/student_form.html', {
        'form': form,
        'page_title': 'Add Student',
    })


@login_required
def student_edit(request, pk):
    """Update an existing student."""
    student = get_object_or_404(Student, pk=pk)

    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f'Student "{student.full_name}" updated successfully.')
            return redirect('student_list')
    else:
        form = StudentForm(instance=student)

    return render(request, 'students/student_form.html', {
        'form': form,
        'page_title': 'Edit Student',
        'student': student,
    })


@login_required
def student_detail(request, pk):
    """
    Show a single student's full profile, plus quick attendance and marks
    summaries so the profile page doubles as a snapshot. "Attendance" and
    "Marks" buttons jump to their filtered lists for this student.
    """
    student = get_object_or_404(Student, pk=pk)

    attendance_qs = student.attendance_records.all()
    total_classes = attendance_qs.count()
    present_count = attendance_qs.filter(status='Present').count()
    absent_count = attendance_qs.filter(status='Absent').count()
    attendance_percentage = (
        round((present_count / total_classes) * 100, 2) if total_classes else 0
    )

    # Marks.percentage and Marks.grade are @property methods (Phase 3),
    # computed per-exam. Here we roll them up into one overall average
    # across every exam this student has taken, for a single at-a-glance
    # figure on the profile page.
    marks_qs = student.marks_records.all()
    marks_count = marks_qs.count()
    if marks_count:
        overall_percentage = round(
            sum(m.percentage for m in marks_qs) / marks_count, 2
        )
    else:
        overall_percentage = 0

    # Fees.remaining_amount / payment_status are already stored (Phase 3's
    # Fees.save() computes them), so summing across all of a student's fee
    # records (e.g. one per semester) gives an overall picture without
    # recomputation here.
    fees_qs = student.fee_records.all()
    total_fee_sum = sum((f.total_fee for f in fees_qs), Decimal('0'))
    total_paid_sum = sum((f.paid_amount for f in fees_qs), Decimal('0'))
    total_remaining_sum = sum((f.remaining_amount for f in fees_qs), Decimal('0'))
    if not fees_qs:
        overall_fee_status = None
    elif total_remaining_sum <= 0:
        overall_fee_status = 'Paid'
    elif total_paid_sum > 0:
        overall_fee_status = 'Partial'
    else:
        overall_fee_status = 'Pending'

    context = {
        'student': student,
        'total_classes': total_classes,
        'present_count': present_count,
        'absent_count': absent_count,
        'attendance_percentage': attendance_percentage,
        'marks_count': marks_count,
        'overall_percentage': overall_percentage,
        'total_fee_sum': total_fee_sum,
        'total_paid_sum': total_paid_sum,
        'total_remaining_sum': total_remaining_sum,
        'overall_fee_status': overall_fee_status,
    }
    return render(request, 'students/student_detail.html', context)


@login_required
def student_delete(request, pk):
    """
    Confirm-then-delete a student.

    GET  -> shows the confirmation page (student_confirm_delete.html).
    POST -> actually deletes the record. Deleting only on POST prevents a
    student from being deleted by simply visiting/crawling a GET URL.
    """
    student = get_object_or_404(Student, pk=pk)

    if request.method == 'POST':
        name = student.full_name
        student.delete()
        messages.success(request, f'Student "{name}" deleted successfully.')
        return redirect('student_list')

    return render(request, 'students/student_confirm_delete.html', {'student': student})


# ---------------------------------------------------------------------------
# Department CRUD (Phase 13)
# ---------------------------------------------------------------------------

@login_required
def department_list(request):
    """
    Lists all departments. Departments and Courses are small, low-volume
    reference tables (typically a handful of rows), so no pagination is
    needed here the way it is for the Student list.
    """
    departments = Department.objects.all()
    return render(request, 'departments/department_list.html', {'departments': departments})


@login_required
def department_add(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            department = form.save()
            messages.success(request, f'Department "{department.department_name}" added successfully.')
            return redirect('department_list')
    else:
        form = DepartmentForm()

    return render(request, 'departments/department_form.html', {
        'form': form,
        'page_title': 'Add Department',
    })


@login_required
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)

    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, f'Department "{department.department_name}" updated successfully.')
            return redirect('department_list')
    else:
        form = DepartmentForm(instance=department)

    return render(request, 'departments/department_form.html', {
        'form': form,
        'page_title': 'Edit Department',
        'department': department,
    })


@login_required
def department_delete(request, pk):
    """
    Deletes a department (POST only — triggered by a JS confirm() dialog
    on the delete button in department_list.html, rather than a separate
    confirmation page).

    Department.students uses on_delete=PROTECT (Phase 3), so trying to
    delete a department that still has students enrolled raises a
    ProtectedError instead of silently cascading — we catch that here and
    show a clear error message instead of a 500 crash.
    """
    department = get_object_or_404(Department, pk=pk)

    if request.method == 'POST':
        name = department.department_name
        try:
            department.delete()
            messages.success(request, f'Department "{name}" deleted successfully.')
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}" — one or more students are still enrolled in this department.'
            )
        return redirect('department_list')

    return redirect('department_list')


# ---------------------------------------------------------------------------
# Course CRUD (Phase 13)
# ---------------------------------------------------------------------------

@login_required
def course_list(request):
    courses = Course.objects.select_related('department').all()
    return render(request, 'courses/course_list.html', {'courses': courses})


@login_required
def course_add(request):
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save()
            messages.success(request, f'Course "{course.course_name}" added successfully.')
            return redirect('course_list')
    else:
        form = CourseForm()

    return render(request, 'courses/course_form.html', {
        'form': form,
        'page_title': 'Add Course',
    })


@login_required
def course_edit(request, pk):
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, f'Course "{course.course_name}" updated successfully.')
            return redirect('course_list')
    else:
        form = CourseForm(instance=course)

    return render(request, 'courses/course_form.html', {
        'form': form,
        'page_title': 'Edit Course',
        'course': course,
    })


@login_required
def course_delete(request, pk):
    """
    Deletes a course (POST only, same JS-confirm pattern as departments).
    Course.students and Course.subjects both use on_delete=PROTECT/CASCADE
    respectively — a course with enrolled students can't be deleted; a
    course with subjects would cascade-delete those subjects, so we warn
    either way via the ProtectedError catch for the student case.
    """
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        name = course.course_name
        try:
            course.delete()
            messages.success(request, f'Course "{name}" deleted successfully.')
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{name}" — one or more students are still enrolled in this course.'
            )
        return redirect('course_list')

    return redirect('course_list')


# ---------------------------------------------------------------------------
# Subject CRUD (Phase 14)
# ---------------------------------------------------------------------------

@login_required
def subject_list(request):
    """
    Lists all subjects. Like Departments/Courses, this is reference data
    with a modest row count, so no pagination is used.
    """
    subjects = Subject.objects.select_related('course', 'course__department').all()
    return render(request, 'subjects/subject_list.html', {'subjects': subjects})


@login_required
def subject_add(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save()
            messages.success(request, f'Subject "{subject.subject_name}" added successfully.')
            return redirect('subject_list')
    else:
        form = SubjectForm()

    return render(request, 'subjects/subject_form.html', {
        'form': form,
        'page_title': 'Add Subject',
    })


@login_required
def subject_edit(request, pk):
    subject = get_object_or_404(Subject, pk=pk)

    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, f'Subject "{subject.subject_name}" updated successfully.')
            return redirect('subject_list')
    else:
        form = SubjectForm(instance=subject)

    return render(request, 'subjects/subject_form.html', {
        'form': form,
        'page_title': 'Edit Subject',
        'subject': subject,
    })


@login_required
def subject_delete(request, pk):
    """
    Deletes a subject (POST only, JS-confirm pattern from the list row).

    Unlike Department/Course, Subject has no PROTECT relationships to
    worry about — Attendance.subject and Marks.subject both use
    on_delete=CASCADE (Phase 3), meaning deleting a subject deliberately
    removes its attendance/marks records too. The confirmation dialog
    below makes that consequence explicit before it happens.
    """
    subject = get_object_or_404(Subject, pk=pk)

    if request.method == 'POST':
        name = subject.subject_name
        subject.delete()
        messages.success(request, f'Subject "{name}" deleted successfully.')
        return redirect('subject_list')

    return redirect('subject_list')


# ---------------------------------------------------------------------------
# Attendance CRUD (Phase 15)
# ---------------------------------------------------------------------------

@login_required
def attendance_list(request):
    """
    Lists attendance records with search (student name/ID) and filters
    (student, subject, date) — same pattern as the Student list in
    Phase 12. Linking here with ?student=<pk> (as done from the student
    profile page) pre-filters to just that student's records.
    """
    records = Attendance.objects.select_related('student', 'subject').all()

    query = request.GET.get('q', '').strip()
    if query:
        records = records.filter(
            Q(student__student_id__icontains=query)
            | Q(student__first_name__icontains=query)
            | Q(student__last_name__icontains=query)
        )

    student_id = request.GET.get('student', '')
    if student_id:
        records = records.filter(student_id=student_id)

    subject_id = request.GET.get('subject', '')
    if subject_id:
        records = records.filter(subject_id=subject_id)

    date = request.GET.get('date', '')
    if date:
        records = records.filter(date=date)

    paginator = Paginator(records, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    querystring = request.GET.copy()
    querystring.pop('page', None)

    context = {
        'page_obj': page_obj,
        'students': Student.objects.all(),
        'subjects': Subject.objects.all(),
        'query': query,
        'selected_student': student_id,
        'selected_subject': subject_id,
        'selected_date': date,
        'querystring': querystring.urlencode(),
    }
    return render(request, 'attendance/attendance_list.html', context)


@login_required
def attendance_add(request):
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Attendance recorded successfully.')
            return redirect('attendance_list')
    else:
        form = AttendanceForm()

    return render(request, 'attendance/attendance_form.html', {
        'form': form,
        'page_title': 'Add Attendance',
    })


@login_required
def attendance_edit(request, pk):
    attendance = get_object_or_404(Attendance, pk=pk)

    if request.method == 'POST':
        form = AttendanceForm(request.POST, instance=attendance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Attendance updated successfully.')
            return redirect('attendance_list')
    else:
        form = AttendanceForm(instance=attendance)

    return render(request, 'attendance/attendance_form.html', {
        'form': form,
        'page_title': 'Edit Attendance',
        'attendance': attendance,
    })


@login_required
def attendance_delete(request, pk):
    """Deletes an attendance record (POST only, JS-confirm from the list row)."""
    attendance = get_object_or_404(Attendance, pk=pk)

    if request.method == 'POST':
        attendance.delete()
        messages.success(request, 'Attendance record deleted successfully.')
        return redirect('attendance_list')

    return redirect('attendance_list')


# ---------------------------------------------------------------------------
# Marks CRUD (Phase 16)
# ---------------------------------------------------------------------------

@login_required
def marks_list(request):
    """
    Lists marks records with search (student name/ID) and filters
    (student, subject, exam type) — same pattern as Attendance (Phase 15).
    grade and percentage are computed on the fly via Marks' @property
    methods (Phase 3), so the template can just print
    record.percentage / record.grade directly.
    """
    records = Marks.objects.select_related('student', 'subject').all()

    query = request.GET.get('q', '').strip()
    if query:
        records = records.filter(
            Q(student__student_id__icontains=query)
            | Q(student__first_name__icontains=query)
            | Q(student__last_name__icontains=query)
        )

    student_id = request.GET.get('student', '')
    if student_id:
        records = records.filter(student_id=student_id)

    subject_id = request.GET.get('subject', '')
    if subject_id:
        records = records.filter(subject_id=subject_id)

    exam_type = request.GET.get('exam_type', '')
    if exam_type:
        records = records.filter(exam_type=exam_type)

    paginator = Paginator(records, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    querystring = request.GET.copy()
    querystring.pop('page', None)

    context = {
        'page_obj': page_obj,
        'students': Student.objects.all(),
        'subjects': Subject.objects.all(),
        'exam_types': Marks.EXAM_TYPE_CHOICES,
        'query': query,
        'selected_student': student_id,
        'selected_subject': subject_id,
        'selected_exam_type': exam_type,
        'querystring': querystring.urlencode(),
    }
    return render(request, 'marks/marks_list.html', context)


@login_required
def marks_add(request):
    if request.method == 'POST':
        form = MarksForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Marks recorded successfully.')
            return redirect('marks_list')
    else:
        form = MarksForm()

    return render(request, 'marks/marks_form.html', {
        'form': form,
        'page_title': 'Add Marks',
    })


@login_required
def marks_edit(request, pk):
    marks = get_object_or_404(Marks, pk=pk)

    if request.method == 'POST':
        form = MarksForm(request.POST, instance=marks)
        if form.is_valid():
            form.save()
            messages.success(request, 'Marks updated successfully.')
            return redirect('marks_list')
    else:
        form = MarksForm(instance=marks)

    return render(request, 'marks/marks_form.html', {
        'form': form,
        'page_title': 'Edit Marks',
        'marks': marks,
    })


@login_required
def marks_delete(request, pk):
    """Deletes a marks record (POST only, JS-confirm from the list row)."""
    marks = get_object_or_404(Marks, pk=pk)

    if request.method == 'POST':
        marks.delete()
        messages.success(request, 'Marks record deleted successfully.')
        return redirect('marks_list')

    return redirect('marks_list')


# ---------------------------------------------------------------------------
# Fees CRUD (Phase 17)
# ---------------------------------------------------------------------------

@login_required
def fees_list(request):
    """
    Lists fee records with search (student name/ID) and a payment status
    filter. remaining_amount and payment_status are already stored
    columns (auto-calculated by Fees.save() in Phase 3), so no extra
    computation is needed here — just display them.
    """
    records = Fees.objects.select_related('student').all()

    query = request.GET.get('q', '').strip()
    if query:
        records = records.filter(
            Q(student__student_id__icontains=query)
            | Q(student__first_name__icontains=query)
            | Q(student__last_name__icontains=query)
        )

    student_id = request.GET.get('student', '')
    if student_id:
        records = records.filter(student_id=student_id)

    payment_status = request.GET.get('payment_status', '')
    if payment_status:
        records = records.filter(payment_status=payment_status)

    paginator = Paginator(records, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    querystring = request.GET.copy()
    querystring.pop('page', None)

    context = {
        'page_obj': page_obj,
        'students': Student.objects.all(),
        'payment_statuses': Fees.PAYMENT_STATUS_CHOICES,
        'query': query,
        'selected_student': student_id,
        'selected_payment_status': payment_status,
        'querystring': querystring.urlencode(),
    }
    return render(request, 'fees/fee_list.html', context)


@login_required
def fees_add(request):
    if request.method == 'POST':
        form = FeesForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fee record added successfully.')
            return redirect('fees_list')
    else:
        form = FeesForm()

    return render(request, 'fees/fee_form.html', {
        'form': form,
        'page_title': 'Add Fee Record',
    })


@login_required
def fees_edit(request, pk):
    fee = get_object_or_404(Fees, pk=pk)

    if request.method == 'POST':
        form = FeesForm(request.POST, instance=fee)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fee record updated successfully.')
            return redirect('fees_list')
    else:
        form = FeesForm(instance=fee)

    return render(request, 'fees/fee_form.html', {
        'form': form,
        'page_title': 'Edit Fee Record',
        'fee': fee,
    })


@login_required
def fees_delete(request, pk):
    """Deletes a fee record (POST only, JS-confirm from the list row)."""
    fee = get_object_or_404(Fees, pk=pk)

    if request.method == 'POST':
        fee.delete()
        messages.success(request, 'Fee record deleted successfully.')
        return redirect('fees_list')

    return redirect('fees_list')
