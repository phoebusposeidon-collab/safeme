import uuid
from django.db import models
from django.conf import settings

class EvacuationCenter(models.Model):
    STATUS_CHOICES = [
        ('Active','Active'),
        ('Inactive','Inactive'),
        ('Under Maintenance','Under Maintenance'),
    ]
    center_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.CASCADE, related_name='evacuation_centers', db_index=True)
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300)
    capacity = models.PositiveIntegerField()
    current_occupancy = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active', db_index=True)
    contact_person = models.CharField(max_length=200, blank=True)
    contact_number = models.CharField(max_length=20, blank=True)
    managed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_centers')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'evacuation_centers'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.status})"

    @property
    def available_space(self):
        return max(0, self.capacity - self.current_occupancy)

    @property
    def occupancy_rate(self):
        if self.capacity == 0:
            return 0
        return round((self.current_occupancy / self.capacity) * 100, 1)

class EvacuationRecord(models.Model):
    ENTRY_CHOICES = [
        ('Checked-in','Checked-in'),
        ('Departed','Departed'),
    ]
    record_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    disaster = models.ForeignKey('core.Disaster', on_delete=models.SET_NULL, null=True, blank=True, related_name='evacuation_records')
    center = models.ForeignKey(EvacuationCenter, on_delete=models.CASCADE, related_name='records')
    household = models.ForeignKey('households.Household', on_delete=models.CASCADE, related_name='evacuation_records')
    entry_status = models.CharField(max_length=20, choices=ENTRY_CHOICES, default='Checked-in')
    entered_at = models.DateTimeField(auto_now_add=True)
    has_water = models.BooleanField(default=False)
    has_electricity = models.BooleanField(default=False)
    has_medical = models.BooleanField(default=False)
    has_food = models.BooleanField(default=False)
    discharged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'evacuation_records'
        ordering = ['-entered_at']

    def __str__(self):
        return f"{self.household} at {self.center} - {self.entry_status}"
