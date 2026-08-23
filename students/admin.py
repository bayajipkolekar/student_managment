from django.contrib import admin

from .models import Attendance, Course, Department, Fees, Marks, Student, Subject


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('department_id', 'department_name', 'created_at')
    search_fields = ('department_name',)
    ordering = ('department_name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('course_id', 'course_name', 'course_code', 'department', 'duration')
    list_filter = ('department',)
    search_fields = ('course_name', 'course_code')
    ordering = ('course_name',)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('subject_id', 'subject_name', 'subject_code', 'course', 'semester')
    list_filter = ('course', 'semester')
    search_fields = ('subject_name', 'subject_code')
    ordering = ('course', 'semester', 'subject_name')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        'student_id', 'first_name', 'last_name', 'email', 'phone',
        'course', 'department', 'gender', 'admission_date',
    )
    list_filter = ('department', 'course', 'gender', 'admission_date')
    search_fields = ('student_id', 'first_name', 'last_name', 'email', 'phone')
    ordering = ('student_id',)
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'admission_date'


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('attendance_id', 'student', 'subject', 'date', 'status')
    list_filter = ('status', 'subject', 'date')
    search_fields = ('student__student_id', 'student__first_name', 'student__last_name')
    ordering = ('-date',)
    date_hierarchy = 'date'


@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = (
        'marks_id', 'student', 'subject', 'exam_type',
        'marks_obtained', 'total_marks', 'grade', 'exam_date',
    )
    list_filter = ('exam_type', 'subject', 'exam_date')
    search_fields = ('student__student_id', 'student__first_name', 'student__last_name')
    ordering = ('-exam_date',)

    @admin.display(description='Grade')
    def grade(self, obj):
        return obj.grade


@admin.register(Fees)
class FeesAdmin(admin.ModelAdmin):
    list_display = (
        'fee_id', 'student', 'total_fee', 'paid_amount',
        'remaining_amount', 'payment_status', 'payment_date',
    )
    list_filter = ('payment_status', 'payment_date')
    search_fields = ('student__student_id', 'student__first_name', 'student__last_name')
    ordering = ('-payment_date',)
    readonly_fields = ('remaining_amount', 'payment_status')
