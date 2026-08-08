from rest_framework import serializers
from .models import Barangay, Disaster, AuditLog

class BarangaySerializer(serializers.ModelSerializer):
    class Meta:
        model = Barangay
        fields = '__all__'
        read_only_fields = ['barangay_id','created_at']

class DisasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Disaster
        fields = '__all__'
        read_only_fields = ['disaster_id','declared_at']

class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True, default=None)
    class Meta:
        model = AuditLog
        fields = ['audit_id','user','username','action','table_affected','record_id','ip_address','performed_at']
        read_only_fields = fields
