import csv
from django.core.management.base import BaseCommand
from trainer.models import Trainer
import os

class Command(BaseCommand):
    help = 'Import trainer data from a CSV file'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')

    def handle(self, *args, **options):
        csv_file = options['csv_file']

        if not os.path.exists(csv_file):
            self.stderr.write(self.style.ERROR(f"File not found: {csv_file}"))
            return

        with open(csv_file, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                code_name = row.get("code_name")
                if not code_name:
                    self.stderr.write(self.style.WARNING("Skipping row without code_name"))
                    continue

                # Build defaults dynamically from CSV Columns
                defaults = {}
                for field in ["name","email_id","courses","tasks_applicable","reporting_manager"]:
                    if field in row and row[field].strip(): #only update if non blank
                        defaults[field] = row[field].strip()

                Trainer.objects.update_or_create(
                    code_name = code_name,   # use code_name as the natural key
                    defaults = defaults)
                count += 1

        self.stdout.write(self.style.SUCCESS(f"{count} trainer records imported successfully."))

