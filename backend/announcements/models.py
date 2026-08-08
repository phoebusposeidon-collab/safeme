import uuid
from django.db import models
from django.conf import settings

class Announcement(models.Model):
    announcement_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.CASCADE, related_name='announcements', db_index=True, null=True, blank=True)
    title = models.CharField(max_length=300)
    body = models.TextField()
    is_public = models.BooleanField(default=True, db_index=True)
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='announcements')
    published_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'announcements'
        ordering = ['-published_at']

    def __str__(self):
        return self.title

class AnnouncementCategory(models.Model):
    CATEGORY_CHOICES = [
        ('Advisory','Advisory'),
        ('Alert','Alert'),
        ('Informational','Informational'),
        ('Emergency','Emergency'),
    ]
    announcement_category_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name='categories')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)

    class Meta:
        db_table = 'announcement_categories'

    def __str__(self):
        return f"{self.announcement.title} - {self.category}"

class SmsNotification(models.Model):
    RECIPIENT_CHOICES = [
        ('All','All'),
        ('High','High'),
        ('Medium','Medium'),
        ('Low','Low'),
        ('Custom','Custom'),
    ]
    STATUS_CHOICES = [
        ('Pending','Pending'),
        ('Sent','Sent'),
        ('Partially Sent','Partially Sent'),
        ('Failed','Failed'),
    ]
    APPROVAL_CHOICES = [
        ('Pending','Pending'),
        ('Approved','Approved'),
        ('Denied','Denied'),
    ]
    sms_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.CASCADE, related_name='sms_notifications', db_index=True)
    subject = models.CharField(max_length=300)
    message_body = models.TextField()
    recipient_type = models.CharField(max_length=20, choices=RECIPIENT_CHOICES, default='All', db_index=True)
    total_recipients = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending', db_index=True)
    approval_status = models.CharField(max_length=20, choices=APPROVAL_CHOICES, default='Pending', db_index=True)
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='initiated_sms')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_sms')
    approved_at = models.DateTimeField(null=True, blank=True)
    custom_households = models.ManyToManyField('households.Household', blank=True, related_name='custom_sms')
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'sms_notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subject} [{self.recipient_type}] - {self.approval_status}/{self.status}"

class SmsLog(models.Model):
    STATUS_CHOICES = [
        ('Delivered','Delivered'),
        ('Failed','Failed'),
        ('Pending','Pending'),
    ]
    log_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sms = models.ForeignKey(SmsNotification, on_delete=models.CASCADE, related_name='logs')
    household = models.ForeignKey('households.Household', on_delete=models.SET_NULL, null=True, blank=True)
    contact_number = models.CharField(max_length=20)
    delivery_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    gateway_response = models.TextField(blank=True, null=True)
    siren_fallback = models.BooleanField(default=False, help_text="True if no contact number, flagged for siren")
    sent_at = models.DateTimeField(auto_now_add=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'sms_logs'
        ordering = ['-sent_at']

    def __str__(self):
        return f"{self.contact_number} - {self.delivery_status}"
