from django.contrib import admin
from .models import *   # import your model

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("project_code", "name", "course")
    search_fields = ("project_code", "name")
    list_filter = ("course",)

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("student_name", "student_email", "team_id")
    search_fields = ("student_name", "student_email", "team_id")

@admin.register(ProjectSubmission)
class ProjectSubmissionAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "team_id", "project", "status", "submitted_at")
    search_fields = ("name", "email", "team_id", "project__project_code")
    list_filter = ("status", "submitted_at")
