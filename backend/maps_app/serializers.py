from rest_framework import serializers
from .models import HazardMap

class HazardMapSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    uploaded_by_username = serializers.CharField(source='uploaded_by.username', read_only=True, default=None)
    class Meta:
        model = HazardMap
        fields = ['map_id','barangay','barangay_name','map_title','hazard_type','source','map_url','description','uploaded_by','uploaded_by_username','uploaded_at','is_archived']
        read_only_fields = ['map_id','uploaded_at','uploaded_by']

class HazardMapPublicSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    class Meta:
        model = HazardMap
        fields = ['map_id','barangay_name','map_title','hazard_type','source','map_url','description']
        read_only_fields = fields
