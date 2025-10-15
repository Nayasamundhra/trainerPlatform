from django.db import models

class Batch(models.Model):
    batch_name = models.CharField(max_length=255)
    webinar_id = models.CharField(max_length=100 , null = True)  # Assuming webinar_id has a max length of 100
    zoom_poll = models.TextField(blank=True, null=True)  # Optional field
    zoom_id = models.CharField(max_length = 250 , null = True)
    trainer = models.CharField(max_length=255, null = True)
    timing=models.CharField(max_length=255,null=True)
    email_sent=models.CharField(max_length=255,null=True)

    def __str__(self):
        return self.batch_name
