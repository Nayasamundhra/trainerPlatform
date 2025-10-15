import csv
import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings

class Command(BaseCommand):
    help = 'Delete all users and recreate from CSV file in project root'

    def handle(self, *args, **kwargs):
        csv_path = os.path.join(settings.BASE_DIR, 'usernames.csv')

        if not os.path.exists(csv_path):
            self.stderr.write(f"CSV file not found: {csv_path}")
            return

        # Step 1: Delete all users
        User.objects.all().delete()
        self.stdout.write(self.style.WARNING("✅ All existing users deleted."))

        # Step 2: Read and create users from CSV
        with open(csv_path, newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                username = row['username']
                password = row['password']
                email = row['email']
                is_staff = row['is_staff'].strip().lower() == 'true'
                is_superuser = row['is_superuser'].strip().lower() == 'true'

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                user.is_staff = is_staff
                user.is_superuser = is_superuser
                user.save()

                self.stdout.write(self.style.SUCCESS(f"✅ Created user: {username}"))
