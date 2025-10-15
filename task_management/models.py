from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    usertype = models.CharField(max_length=10, choices=[('admin', 'Admin'),('trainer','Trainer'), ('user', 'User')])
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='task_management_users',  
        blank=True,
        help_text='The groups this user belongs to.',
        related_query_name='task_management_user'
    )

    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='task_management_users',
        blank=True,
        help_text='Specific permissions for this user.',
        related_query_name='task_management_user'
    )

