import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone

class UserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('Username required')
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('role', 'Barangay Secretary')
        extra_fields.setdefault('status', 'Active')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(username, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('Barangay Secretary', 'Barangay Secretary'),
        ('MDRRMO Officer', 'MDRRMO Officer'),
        ('BDRRMC Chairperson', 'BDRRMC Chairperson'),
        ('Barangay Kagawad-Tanod', 'Barangay Kagawad-Tanod'),
        ('Barangay Healthworker', 'Barangay Healthworker'),
        ('Resident', 'Resident'),
    ]
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
        ('Archived', 'Archived'),
    ]
    user_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.SET_NULL, null=True, blank=True, related_name='users', db_index=True)
    username = models.CharField(max_length=150, unique=True, db_index=True)
    email = models.EmailField(blank=True, null=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active', db_index=True)
    assigned_purok = models.CharField(max_length=100, blank=True, null=True, help_text="For BHW: purok assignment")
    household = models.ForeignKey('households.Household', on_delete=models.SET_NULL, null=True, blank=True, related_name='resident_users')
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)  # for Django auth
    date_joined = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users'

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def id(self):
        return self.user_id

    @property
    def is_archived(self):
        return self.status == 'Archived'

class UserAddress(models.Model):
    address_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    street = models.CharField(max_length=200, blank=True)
    sitio = models.CharField(max_length=100, blank=True)
    barangay = models.CharField(max_length=100, blank=True)
    municipality = models.CharField(max_length=100, blank=True, default='Baclayon')
    province = models.CharField(max_length=100, blank=True, default='Bohol')
    address_type = models.CharField(max_length=50, blank=True, help_text="Present/Permanent etc")

    class Meta:
        db_table = 'user_addresses'

    def __str__(self):
        return f"{self.user.username} - {self.address_type}"

class EmergencyContact(models.Model):
    ROLE_CHOICES = [
        ('MDRRMO', 'MDRRMO'),
        ('BDRRMC', 'BDRRMC'),
        ('Barangay Secretary', 'Barangay Secretary'),
        ('Health Worker', 'Health Worker'),
        ('PNP', 'PNP'),
        ('BFP', 'BFP'),
        ('Coast Guard', 'Coast Guard'),
        ('Other', 'Other'),
    ]
    contact_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.CASCADE, related_name='emergency_contacts', db_index=True)
    name = models.CharField(max_length=200)
    organization = models.CharField(max_length=200, blank=True)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default='Other')
    contact_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'emergency_contacts'

    def __str__(self):
        return f"{self.name} - {self.contact_number}"
