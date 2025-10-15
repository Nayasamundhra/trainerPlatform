import csv
import os
from django.core.management.base import BaseCommand
from evaluation.models import Project

class Command(BaseCommand):
    help = "Load project data from CSV files into Project model"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            required=True,
            help="Path to the CSV file to load",
        )

    def handle(self, *args, **options):
        file_path = options["file"]

        if not os.path.exists(file_path):
            self.stderr.write(self.style.ERROR(f"File not found: {file_path}"))
            return

        filename = os.path.basename(file_path)
        course = filename[:3].upper()
        self.stdout.write(self.style.NOTICE(f"Detected course: {course}"))

        # Try UTF-8 first, fallback to latin-1
        for encoding in ["utf-8", "latin-1"]:
            try:
                with open(file_path, newline="", encoding=encoding) as csvfile:
                    reader = csv.DictReader(csvfile)

                    for row in reader:
                        project_code = (
                            row.get("PROJECT CODE")
                            or row.get("Project Code")
                            or row.get("PROJECT_CODE")
                        )
                        if not project_code:
                            continue

                        project, created = Project.objects.update_or_create(
                            project_code=project_code,
                            defaults={
                                "name": row.get("NAME") or row.get("Project Name"),
                                "data_description": row.get("DATA DESCRIPTION"),
                                "links": row.get("Links"),
                                "course": course,
                            },
                        )

                        if created:
                            self.stdout.write(self.style.SUCCESS(f"Added {project_code}"))
                        else:
                            self.stdout.write(self.style.WARNING(f"Updated {project_code}"))
                break  # success, don’t try next encoding

            except UnicodeDecodeError:
                self.stderr.write(self.style.WARNING(
                    f"Failed with {encoding}, retrying with different encoding..."
                ))
                continue

