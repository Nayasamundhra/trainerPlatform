from django import forms
from .models import ProjectSubmission, Team, Project
from .validators import download_and_validate_drive_folder
from . import evaluation
import shutil

class ProjectSubmissionForm(forms.ModelForm):
    class Meta:
        model = ProjectSubmission
        fields = ["name", "email", "team_id", "project", "drive_link"]

    def clean(self):
        cleaned = super().clean()

        email = cleaned.get("email")
        team_id = cleaned.get("team_id")
        url = cleaned.get("drive_link")

        # Validate team
        try:
            team_entry = Team.objects.get(student_email=email)
            if team_entry.team_id != team_id:
                raise forms.ValidationError("Invalid Team ID for this email.")
        except Team.DoesNotExist:
            raise forms.ValidationError("This email is not registered in any team.")

        # Validate project
        project = cleaned.get("project")
        if not Project.objects.filter(project_code=project.project_code).exists():
            raise forms.ValidationError("Invalid Project ID.")

        # Download + validate files
        if url:
            ok, msg, files, tmp_dir = download_and_validate_drive_folder(url, submission_id=email.replace("@", "_"))
            if not ok:
                # cleanup if partial
                if tmp_dir:
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                raise forms.ValidationError(msg)

            # Run evaluation
            summary = evaluation.evaluate_project(files)
            cleaned["evaluation_summary"] = summary
            cleaned["tmp_dir"] = tmp_dir

        return cleaned

