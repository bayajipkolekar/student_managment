from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator, MinValueValidator
from django.db import models


# ---------------------------------------------------------------------------
# Reusable field validators
# ---------------------------------------------------------------------------

phone_validator = RegexValidator(
    regex=r'^\d{10}$',
    message='Phone number must be exactly 10 digits.',
)

pincode_validator = RegexValidator(
    regex=r'^\d{6}$',
    message='Pincode must be exactly 6 digits.',
)


# ---------------------------------------------------------------------------
# Department
# ---------------------------------------------------------------------------

class Department(models.Model):
    """
    A department, e.g. 'Computer Science' or 'Mechanical Engineering'.

    Relationship: One Department -> Many Courses (One-to-Many).
    A Course belongs to exactly one Department, but a Department can offer
    many Courses. That relationship is defined on the Course model below
    using a ForeignKey pointing back to Department.
    """
    department_id = models.AutoField(primary_key=True)
    department_name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['department_name']

    def __str__(self):
        return self.department_name


# ---------------------------------------------------------------------------
# Course
# ---------------------------------------------------------------------------

class Course(models.Model):
    """
    A course offered by a Department, e.g. 'B.Tech Computer Science'.

    Relationship: Many Courses -> One Department (Many-to-One), via the
    `department` ForeignKey. Also: One Course -> Many Subjects (defined on
    the Subject model below).
    """
    course_id = models.AutoField(primary_key=True)
    course_name = models.CharField(max_length=150)
    course_code = models.CharField(max_length=20, unique=True)
    duration = models.PositiveIntegerField(
        help_text='Duration of the course in years.'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='courses',
    )
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['course_name']

    def __str__(self):
        return f'{self.course_name} ({self.course_code})'


# ---------------------------------------------------------------------------
# Subject
# ---------------------------------------------------------------------------

class Subject(models.Model):
    """
    A subject taught within a Course during a specific semester.

    Relationship: Many Subjects -> One Course (Many-to-One), via the
    `course` ForeignKey. Attendance and Marks records (below) each point
    back to a single Subject.
    """
    subject_id = models.AutoField(primary_key=True)
    subject_name = models.CharField(max_length=150)
    subject_code = models.CharField(max_length=20, unique=True)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='subjects',
    )
    semester = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ['course', 'semester', 'subject_name']

    def __str__(self):
        return f'{self.subject_name} ({self.subject_code})'


# ---------------------------------------------------------------------------
# Student
# ---------------------------------------------------------------------------

class Student(models.Model):
    """
    A student enrolled in the college.

    Relationships:
    - Many Students -> One Course (Many-to-One)
    - Many Students -> One Department (Many-to-One)
    - One Student -> One Django User account (One-to-One), so a student can
      log in and see only their own attendance/marks/fees. This link is
      optional (`null=True`) at the model level because Phase 10
      (Authentication) is what actually creates and attaches the account —
      an admin can add a Student record before that account exists.
    """
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]

    student_id = models.CharField(max_length=20, unique=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile',
        help_text='Linked login account for this student (set up during Phase 10).',
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=10, validators=[phone_validator])
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6, validators=[pincode_validator])
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name='students',
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='students',
    )
    admission_date = models.DateField()
    profile_photo = models.ImageField(
        upload_to='student_photos/',
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['student_id']

    def __str__(self):
        return f'{self.student_id} - {self.first_name} {self.last_name}'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

class Attendance(models.Model):
    """
    A single day's attendance record for one student in one subject.

    Relationships: Many-to-One to both Student and Subject — each row
    records one student's status for one subject on one date.
    """
    STATUS_CHOICES = [
        ('Present', 'Present'),
        ('Absent', 'Absent'),
    ]

    attendance_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='attendance_records',
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='attendance_records',
    )
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)

    class Meta:
        ordering = ['-date']
        # A student can only have ONE attendance entry per subject per day.
        unique_together = ('student', 'subject', 'date')

    def __str__(self):
        return f'{self.student.student_id} - {self.subject.subject_code} - {self.date} - {self.status}'


# ---------------------------------------------------------------------------
# Marks
# ---------------------------------------------------------------------------

class Marks(models.Model):
    """
    A student's marks for one exam in one subject.

    Relationships: Many-to-One to both Student and Subject.
    """
    EXAM_TYPE_CHOICES = [
        ('Quiz', 'Quiz'),
        ('Assignment', 'Assignment'),
        ('Midterm', 'Midterm'),
        ('Final', 'Final'),
    ]

    marks_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='marks_records',
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='marks_records',
    )
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPE_CHOICES)
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2)
    total_marks = models.DecimalField(max_digits=6, decimal_places=2)
    exam_date = models.DateField()

    class Meta:
        ordering = ['-exam_date']

    def clean(self):
        # Business rule: marks_obtained cannot exceed total_marks.
        if self.marks_obtained is not None and self.total_marks is not None:
            if self.marks_obtained > self.total_marks:
                raise ValidationError(
                    {'marks_obtained': 'Marks obtained cannot exceed total marks.'}
                )

    @property
    def percentage(self):
        if not self.total_marks:
            return 0
        return round((self.marks_obtained / self.total_marks) * 100, 2)

    @property
    def grade(self):
        """
        Converts percentage into a letter grade:
        90-100 = A+, 80-89 = A, 70-79 = B+, 60-69 = B,
        50-59 = C, 40-49 = D, below 40 = F
        """
        pct = self.percentage
        if pct >= 90:
            return 'A+'
        elif pct >= 80:
            return 'A'
        elif pct >= 70:
            return 'B+'
        elif pct >= 60:
            return 'B'
        elif pct >= 50:
            return 'C'
        elif pct >= 40:
            return 'D'
        return 'F'

    def __str__(self):
        return f'{self.student.student_id} - {self.subject.subject_code} - {self.exam_type}'


# ---------------------------------------------------------------------------
# Fees
# ---------------------------------------------------------------------------

class Fees(models.Model):
    """
    A fee payment record for a student. A student can have multiple Fees
    rows over time (e.g. one per semester or per installment), so this is
    a Many-to-One relationship to Student, not One-to-One.
    """
    PAYMENT_STATUS_CHOICES = [
        ('Paid', 'Paid'),
        ('Partial', 'Partial'),
        ('Pending', 'Pending'),
    ]

    fee_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='fee_records',
    )
    total_fee = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    remaining_amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    payment_date = models.DateField()
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS_CHOICES)

    class Meta:
        ordering = ['-payment_date']

    def clean(self):
        # Business rule: paid amount cannot exceed the total fee.
        if self.paid_amount is not None and self.total_fee is not None:
            if self.paid_amount > self.total_fee:
                raise ValidationError(
                    {'paid_amount': 'Paid amount cannot exceed the total fee.'}
                )

    def save(self, *args, **kwargs):
        # Auto-calculate remaining_amount and payment_status every time
        # this record is saved, so they can never drift out of sync.
        self.remaining_amount = self.total_fee - self.paid_amount
        if self.remaining_amount <= 0:
            self.payment_status = 'Paid'
        elif self.paid_amount > 0:
            self.payment_status = 'Partial'
        else:
            self.payment_status = 'Pending'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.student.student_id} - {self.payment_status} - {self.remaining_amount}'
