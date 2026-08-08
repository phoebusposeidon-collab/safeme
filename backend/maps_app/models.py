import uuid
from django.db import models
from django.conf import settings

class HazardMap(models.Model):
    HAZARD_CHOICES = [
        ('Flood','Flood'),
        ('Storm Surge','Storm Surge'),
        ('Landslide','Landslide'),
        ('Earthquake','Earthquake'),
    ]
    map_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.CASCADE, related_name='hazard_maps', db_index=True)
    map_title = models.CharField(max_length=300)
    hazard_type = models.CharField(max_length=20, choices=HAZARD_CHOICES)
    source = models.CharField(max_length=300, default='Project NOAH (DOST)')
    map_url = models.URLField(max_length=500, help_text="Link to Project NOAH portal")
    description = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'hazard_maps'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.map_title} - {self.hazard_type}"
