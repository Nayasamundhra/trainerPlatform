from django.contrib import admin
from zoom.models import Batch

@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ('batch_name', 'webinar_id', 'zoom_poll_summary','zoom_id','email_sent')  # Fields to display in the list view
    search_fields = ('batch_name', 'webinar_id','zoom_id')  # Fields to include in the search box
    list_filter = ('webinar_id',)  # Filter options in the sidebar

    def zoom_poll_summary(self, obj):
        """Optional: Provide a summary of the zoom_poll field in the list view."""
        return (obj.zoom_poll[:50] + '...') if obj.zoom_poll and len(obj.zoom_poll) > 50 else obj.zoom_poll
    zoom_poll_summary.short_description = "Zoom Poll"

