from django.contrib import admin
from .models import StudentFeedback, Batch

@admin.register(StudentFeedback)
class StudentFeedbackAdmin(admin.ModelAdmin):
    list_display = ("trainer", "bundle_event", "course_event", "rating", "submitted_at")
    list_filter = ("trainer", "course_event", "submitted_at")
    search_fields = ("email", "phone", "bundle_event", "course_event")

@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ("course_event", "bundle_event", "trainer", "from_date", "to_date")
    list_filter = ("trainer", "from_date", "to_date")
    search_fields = ("course_event", "bundle_event", "trainer__name")

