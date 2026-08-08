from rest_framework import serializers
from .models import EvacuationCenter, EvacuationRecord

class EvacuationCenterSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    available_space = serializers.IntegerField(read_only=True)
    occupancy_rate = serializers.FloatField(read_only=True)
    class Meta:
        model = EvacuationCenter
        fields = ['center_id','barangay','barangay_name','name','address','capacity','current_occupancy','available_space','occupancy_rate','status','contact_person','contact_number','managed_by','created_at','updated_at','is_archived','archived_at']
        read_only_fields = ['center_id','created_at','updated_at','archived_at']

class EvacuationCenterPublicSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    available_space = serializers.IntegerField(read_only=True)
    occupancy_rate = serializers.FloatField(read_only=True)
    class Meta:
        model = EvacuationCenter
        fields = ['center_id','barangay_name','name','address','capacity','current_occupancy','available_space','occupancy_rate','status','contact_person','contact_number']
        read_only_fields = fields

class EvacuationRecordSerializer(serializers.ModelSerializer):
    center_name = serializers.CharField(source='center.name', read_only=True)
    household_number = serializers.CharField(source='household.household_number', read_only=True)
    barangay_name = serializers.CharField(source='center.barangay.name', read_only=True)
    class Meta:
        model = EvacuationRecord
        fields = ['record_id','disaster','center','center_name','household','household_number','barangay_name','entry_status','entered_at','has_water','has_electricity','has_medical','has_food','discharged_at']
        read_only_fields = ['record_id','entered_at']
