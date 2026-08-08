from rest_framework import serializers
from .models import Household, HouseholdMember, VulnerabilityIndicator

class HouseholdMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = HouseholdMember
        fields = ['member_id','household','full_name','age','sex','relationship','is_senior_citizen','is_pwd','is_pregnant','is_child','created_at','is_archived']
        read_only_fields = ['member_id','created_at']

class VulnerabilityIndicatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = VulnerabilityIndicator
        fields = ['indicator_id','household','has_senior_citizen','has_pwd','has_pregnant_member','has_child','has_solo_parent',
                  'house_material','roof_material','hazard_zone','flood_prone','storm_surge_prone','landslide_prone','coastal_zone',
                  'assessed_by','assessed_at','updated_at']
        read_only_fields = ['indicator_id','assessed_at','updated_at']

class HouseholdSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    vulnerability = VulnerabilityIndicatorSerializer(read_only=True)
    members = HouseholdMemberSerializer(many=True, read_only=True)
    members_count = serializers.IntegerField(source='members.count', read_only=True)

    class Meta:
        model = Household
        fields = ['household_id','barangay','barangay_name','household_number','head_of_family','contact_number','address','purok','total_members',
                  'evacuation_priority','priority_score','encoded_by','created_at','updated_at','is_archived','vulnerability','members','members_count']
        read_only_fields = ['household_id','evacuation_priority','priority_score','created_at','updated_at']

class HouseholdCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Household
        fields = ['household_id','barangay','household_number','head_of_family','contact_number','address','purok','total_members']
        read_only_fields = ['household_id']

class VulnerabilityUpsertSerializer(serializers.Serializer):
    has_senior_citizen = serializers.BooleanField(required=False, default=False)
    has_pwd = serializers.BooleanField(required=False, default=False)
    has_pregnant_member = serializers.BooleanField(required=False, default=False)
    has_child = serializers.BooleanField(required=False, default=False)
    has_solo_parent = serializers.BooleanField(required=False, default=False)
    house_material = serializers.ChoiceField(choices=['Concrete','Mixed','Light','Salvaged'], required=False, default='Mixed')
    roof_material = serializers.ChoiceField(choices=['GI Sheet','Cogon','Mixed','Concrete'], required=False, default='GI Sheet')
    hazard_zone = serializers.ChoiceField(choices=['High','Medium','Low'], required=False, default='Medium')
    flood_prone = serializers.BooleanField(required=False, default=False)
    storm_surge_prone = serializers.BooleanField(required=False, default=False)
    landslide_prone = serializers.BooleanField(required=False, default=False)
    coastal_zone = serializers.BooleanField(required=False, default=False)
