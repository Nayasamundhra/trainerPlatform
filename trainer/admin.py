from django.contrib import admin
from trainer.models import (
    Trainer, Task, TaskType, MockInterviewSlot, TrainerSessionFeedback, 
    DoubtSession, ProjectStatusAssignment, Course, TrainerCourse, 
    CourseEvent, Bundle, Batch, ZoomAccount,
    CDSMaster, CDAMaster, AIEMaster, CDEMaster, CPDMaster
)

@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ['code_name', 'name', 'email_id', 'reporting_manager']
    search_fields = ['code_name', 'name', 'email_id']
    list_filter = ['reporting_manager']

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['code', 'name']
    search_fields = ['code', 'name']

@admin.register(TrainerCourse)
class TrainerCourseAdmin(admin.ModelAdmin):
    list_display = ['trainer', 'course']
    list_filter = ['trainer', 'course']

@admin.register(TaskType)
class TaskTypeAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['trainer', 'assignment_date', 'expected_end_date']
    list_filter = ['trainer', 'assignment_date']
    search_fields = ['trainer__code_name', 'trainer__name']
    filter_horizontal = ['task_types']

@admin.register(CourseEvent)
class CourseEventAdmin(admin.ModelAdmin):
    list_display = ['code', 'code_num', 'start_of_week']
    list_filter = ['code', 'start_of_week']
    search_fields = ['code']

@admin.register(Bundle)
class BundleAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']

@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ['bundle', 'course_event', 'trainer', 'from_date', 'to_date']
    list_filter = ['bundle', 'course_event', 'trainer', 'from_date']
    search_fields = ['bundle__name', 'course_event__code', 'trainer__code_name']

@admin.register(MockInterviewSlot)
class MockInterviewSlotAdmin(admin.ModelAdmin):
    list_display = ['trainer', 'slot_date', 'time', 'day']
    list_filter = ['trainer', 'slot_date', 'day']
    search_fields = ['trainer__code_name']
    ordering = ['slot_date', 'time']

@admin.register(TrainerSessionFeedback)
class TrainerSessionFeedbackAdmin(admin.ModelAdmin):
    list_display = ['trainer', 'date', 'course_event', 'on_time', 'attendees']
    list_filter = ['trainer', 'date', 'course_event', 'on_time']
    search_fields = ['trainer__code_name', 'course_event']

@admin.register(DoubtSession)
class DoubtSessionAdmin(admin.ModelAdmin):
    list_display = ['trainer', 'subject', 'date', 'timing']
    list_filter = ['trainer', 'date']
    search_fields = ['trainer__code_name', 'subject']

@admin.register(ProjectStatusAssignment)
class ProjectStatusAssignmentAdmin(admin.ModelAdmin):
    list_display = ['trainer', 'date', 'account']
    list_filter = ['trainer', 'date', 'account']
    search_fields = ['trainer__code_name', 'account']

@admin.register(ZoomAccount)
class ZoomAccountAdmin(admin.ModelAdmin):
    list_display = ['account_name', 'user_id']
    search_fields = ['account_name', 'user_id']

# Master tables admin
@admin.register(CDSMaster)
class CDSMasterAdmin(admin.ModelAdmin):
    list_display = ['course', 'expected_duration_weeks']
    list_filter = ['course']

@admin.register(CDAMaster)
class CDAMasterAdmin(admin.ModelAdmin):
    list_display = ['course', 'expected_duration_weeks']
    list_filter = ['course']

@admin.register(AIEMaster)
class AIEMasterAdmin(admin.ModelAdmin):
    list_display = ['course', 'expected_duration_weeks']
    list_filter = ['course']

@admin.register(CDEMaster)
class CDEMasterAdmin(admin.ModelAdmin):
    list_display = ['course', 'expected_duration_weeks']
    list_filter = ['course']

@admin.register(CPDMaster)
class CPDMasterAdmin(admin.ModelAdmin):
    list_display = ['course', 'expected_duration_weeks']
    list_filter = ['course']