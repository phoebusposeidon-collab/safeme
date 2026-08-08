import uuid
from django.db import models
from django.conf import settings

class Household(models.Model):
    PRIORITY_CHOICES = [
        ('High', 'High'),
        ('Medium', 'Medium'),
        ('Low', 'Low'),
    ]
    household_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    barangay = models.ForeignKey('core.Barangay', on_delete=models.CASCADE, related_name='households', db_index=True)
    household_number = models.CharField(max_length=50, unique=True, db_index=True)
    head_of_family = models.CharField(max_length=200)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    address = models.CharField(max_length=300)
    purok = models.CharField(max_length=100, db_index=True)
    total_members = models.PositiveIntegerField(default=1)
    evacuation_priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, null=True, blank=True, db_index=True)
    priority_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    encoded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='encoded_households')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'households'
        ordering = ['household_number']
        indexes = [
            models.Index(fields=['barangay', 'purok']),
            models.Index(fields=['evacuation_priority']),
        ]

    def __str__(self):
        return f"{self.household_number} - {self.head_of_family} ({self.purok})"

class HouseholdMember(models.Model):
    SEX_CHOICES = [('Male','Male'),('Female','Female')]
    member_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.ForeignKey(Household, on_delete=models.CASCADE, related_name='members', db_index=True)
    full_name = models.CharField(max_length=200)
    age = models.PositiveIntegerField()
    sex = models.CharField(max_length=10, choices=SEX_CHOICES)
    relationship = models.CharField(max_length=100, blank=True)
    is_senior_citizen = models.BooleanField(default=False)
    is_pwd = models.BooleanField(default=False)
    is_pregnant = models.BooleanField(default=False)
    is_child = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'household_members'
        ordering = ['household','age']

    def __str__(self):
        return f"{self.full_name} ({self.age}) - {self.household.household_number}"

class VulnerabilityIndicator(models.Model):
    HOUSE_MATERIAL_CHOICES = [
        ('Concrete','Concrete'),
        ('Mixed','Mixed'),
        ('Light','Light'),
        ('Salvaged','Salvaged'),
    ]
    ROOF_MATERIAL_CHOICES = [
        ('GI Sheet','GI Sheet'),
        ('Cogon','Cogon'),
        ('Mixed','Mixed'),
        ('Concrete','Concrete'),
    ]
    HAZARD_ZONE_CHOICES = [
        ('High','High'),
        ('Medium','Medium'),
        ('Low','Low'),
    ]
    indicator_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    household = models.OneToOneField(Household, on_delete=models.CASCADE, related_name='vulnerability', db_index=True)
    has_senior_citizen = models.BooleanField(default=False)
    has_pwd = models.BooleanField(default=False)
    has_pregnant_member = models.BooleanField(default=False)
    has_child = models.BooleanField(default=False)
    has_solo_parent = models.BooleanField(default=False)
    house_material = models.CharField(max_length=20, choices=HOUSE_MATERIAL_CHOICES, default='Mixed')
    roof_material = models.CharField(max_length=20, choices=ROOF_MATERIAL_CHOICES, default='GI Sheet')
    hazard_zone = models.CharField(max_length=10, choices=HAZARD_ZONE_CHOICES, default='Medium')
    flood_prone = models.BooleanField(default=False)
    storm_surge_prone = models.BooleanField(default=False)
    landslide_prone = models.BooleanField(default=False)
    coastal_zone = models.BooleanField(default=False)
    assessed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    assessed_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'vulnerability_indicators'

    def __str__(self):
        return f"Vulnerability {self.household.household_number}"
