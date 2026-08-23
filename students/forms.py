from django import forms

from .models import Attendance, Course, Department, Fees, Marks, Student, Subject


# ---------------------------------------------------------------------------
# Shared helper: give every field a Bootstrap 'form-control' class so
# templates don't have to repeat this styling by hand.
# ---------------------------------------------------------------------------

class BootstrapFormMixin:
    """Applies Bootstrap 5 CSS classes to every field automatically."""

    def _style_fields(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput,)):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


# ---------------------------------------------------------------------------
# Department
# ---------------------------------------------------------------------------

class DepartmentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ['department_name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


# ---------------------------------------------------------------------------
# Course
# ---------------------------------------------------------------------------

class CourseForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Course
        fields = ['course_name', 'course_code', 'duration', 'department', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean_course_code(self):
        # Model already enforces unique=True, but validating here gives a
        # friendlier, form-level error message instead of a raw IntegrityError.
        code = self.cleaned_data['course_code'].strip().upper()
        qs = Course.objects.filter(course_code__iexact=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A course with this code already exists.')
        return code


# ---------------------------------------------------------------------------
# Subject
# ---------------------------------------------------------------------------

class SubjectForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['subject_name', 'subject_code', 'course', 'semester']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean_subject_code(self):
        code = self.cleaned_data['subject_code'].strip().upper()
        qs = Subject.objects.filter(subject_code__iexact=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A subject with this code already exists.')
        return code

    def clean_semester(self):
        semester = self.cleaned_data['semester']
        if semester < 1 or semester > 12:
            raise forms.ValidationError('Semester must be between 1 and 12.')
        return semester


# ---------------------------------------------------------------------------
# Student
# ---------------------------------------------------------------------------

class StudentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            'student_id', 'first_name', 'last_name', 'email', 'phone',
            'date_of_birth', 'gender', 'address', 'city', 'state', 'pincode',
            'course', 'department', 'admission_date', 'profile_photo',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'admission_date': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        # profile_photo is a file input; it needs its own Bootstrap class.
        self.fields['profile_photo'].widget.attrs['class'] = 'form-control'

    def clean_student_id(self):
        student_id = self.cleaned_data['student_id'].strip().upper()
        qs = Student.objects.filter(student_id__iexact=student_id)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A student with this Student ID already exists.')
        return student_id

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = Student.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A student with this email already exists.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        dob = cleaned_data.get('date_of_birth')
        admission_date = cleaned_data.get('admission_date')
        # Cross-field validation: admission date must be after date of birth.
        if dob and admission_date and admission_date <= dob:
            raise forms.ValidationError(
                'Admission date must be after the date of birth.'
            )
        return cleaned_data


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

class AttendanceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['student', 'subject', 'date', 'status']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get('student')
        subject = cleaned_data.get('subject')
        date = cleaned_data.get('date')
        if student and subject and date:
            qs = Attendance.objects.filter(student=student, subject=subject, date=date)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(
                    'Attendance for this student, subject, and date is already recorded.'
                )
        return cleaned_data


# ---------------------------------------------------------------------------
# Marks
# ---------------------------------------------------------------------------

class MarksForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Marks
        fields = ['student', 'subject', 'exam_type', 'marks_obtained', 'total_marks', 'exam_date']
        widgets = {
            'exam_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean(self):
        cleaned_data = super().clean()
        marks_obtained = cleaned_data.get('marks_obtained')
        total_marks = cleaned_data.get('total_marks')
        # Same rule as Marks.clean() in models.py, repeated here so the
        # error shows up next to the form field immediately, before save().
        if marks_obtained is not None and total_marks is not None:
            if marks_obtained > total_marks:
                self.add_error('marks_obtained', 'Marks obtained cannot exceed total marks.')
            if marks_obtained < 0:
                self.add_error('marks_obtained', 'Marks obtained cannot be negative.')
        return cleaned_data


# ---------------------------------------------------------------------------
# Fees
# ---------------------------------------------------------------------------

class FeesForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Fees
        # remaining_amount and payment_status are calculated automatically
        # in Fees.save(), so they are deliberately left out of the form.
        fields = ['student', 'total_fee', 'paid_amount', 'payment_date']
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean(self):
        cleaned_data = super().clean()
        total_fee = cleaned_data.get('total_fee')
        paid_amount = cleaned_data.get('paid_amount')
        if total_fee is not None and paid_amount is not None:
            if paid_amount > total_fee:
                self.add_error('paid_amount', 'Paid amount cannot exceed the total fee.')
            if paid_amount < 0:
                self.add_error('paid_amount', 'Paid amount cannot be negative.')
        return cleaned_data
