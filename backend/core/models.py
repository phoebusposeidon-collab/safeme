import uuid
from django.db import models
from django.conf import settings

class Barangay(models.Model):
    barangay_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    municipality = models.CharField(max_length=100, default='Baclayon')
    province = models.CharField(max_length=100, default='Bohol')
    contact_number = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'barangays'
        verbose_name_plural = 'barangays'
        ordering = ['name']

    def __str__(self):
        return f"{self.name}, {self.municipality}"

class Disaster(models.Model):
    TYPE_CHOICES = [
        ('Flood', 'Flood'),
        ('Storm Surge', 'Storm Surge'),
        ('Landslide', 'Landslide'),
        ('Earthquake', 'Earthquake'),
        ('Fire', 'Fire'),
        ('Other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('Ongoing', 'Ongoing'),
        ('Resolved', 'Resolved'),
    ]
    disaster_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Ongoing', db_index=True)
    declared_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'disasters'
        ordering = ['-declared_at']

    def __str__(self):
        return f"{self.name} ({self.type}) - {self.status}"

class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('Create', 'Create'),
        ('Update', 'Update'),
        ('Archive', 'Archive'),
        ('Restore', 'Restore'),
        ('Login', 'Login'),
    ]
    audit_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    table_affected = models.CharField(max_length=100)
    record_id = models.CharField(max_length=100)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    performed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-performed_at']
        # append-only: no update/delete via API

    def __str__(self):
        return f"{self.action} on {self.table_affected} by {self.user} at {self.performed_at}"
