from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, UserAddress, EmergencyContact

class UserAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAddress
        fields = ['address_id','user','street','sitio','barangay','municipality','province','address_type']
        read_only_fields = ['address_id']

class UserSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True, default=None)
    addresses = UserAddressSerializer(many=True, read_only=True)
    class Meta:
        model = User
        fields = ['user_id','username','email','contact_number','role','status','barangay','barangay_name','assigned_purok','household','is_active','date_joined','addresses','created_at']
        read_only_fields = ['user_id','date_joined','created_at']
        extra_kwargs = {'barangay': {'required': False, 'allow_null': True}}

class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, min_length=6)
    class Meta:
        model = User
        fields = ['user_id','username','email','contact_number','password','role','status','barangay','assigned_purok','household']
        read_only_fields = ['user_id']
    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['email','contact_number','role','status','barangay','assigned_purok','household','is_active']
        extra_kwargs = {'role': {'required': False}}

class SelfUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['email','contact_number']
        
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=False)
    new_password = serializers.CharField(min_length=6, required=True)

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

class EmergencyContactSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    class Meta:
        model = EmergencyContact
        fields = ['contact_id','barangay','barangay_name','name','organization','role','contact_number','email','is_active','created_at','is_archived','archived_at']
        read_only_fields = ['contact_id','created_at','archived_at']
