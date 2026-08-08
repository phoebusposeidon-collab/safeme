from rest_framework import serializers
from .models import Announcement, AnnouncementCategory, SmsNotification, SmsLog
# lazy: import Household for queryset default (avoid circular at runtime)
try:
    from households.models import Household
    _household_qs = Household.objects.all()
except Exception:
    _household_qs = None

class AnnouncementCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AnnouncementCategory
        fields = ['announcement_category_id','announcement','category']
        read_only_fields = ['announcement_category_id']

class AnnouncementSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True, default=None)
    categories = AnnouncementCategorySerializer(many=True, read_only=True)
    category_list = serializers.ListField(child=serializers.ChoiceField(choices=['Advisory','Alert','Informational','Emergency']), write_only=True, required=False)
    posted_by_username = serializers.CharField(source='posted_by.username', read_only=True, default=None)
    class Meta:
        model = Announcement
        fields = ['announcement_id','barangay','barangay_name','title','body','is_public','posted_by','posted_by_username','published_at','expires_at','created_at','updated_at','is_archived','categories','category_list']
        read_only_fields = ['announcement_id','published_at','created_at','updated_at','posted_by']

class SmsNotificationSerializer(serializers.ModelSerializer):
    barangay_name = serializers.CharField(source='barangay.name', read_only=True)
    initiated_by_username = serializers.CharField(source='initiated_by.username', read_only=True, default=None)
    approved_by_username = serializers.CharField(source='approved_by.username', read_only=True, default=None)
    # Use empty queryset initially; will be set in __init__ to real Household QS
    custom_households = serializers.PrimaryKeyRelatedField(many=True, required=False, allow_empty=True, queryset=Household.objects.none() if _household_qs is not None else None)
    class Meta:
        model = SmsNotification
        fields = ['sms_id','barangay','barangay_name','subject','message_body','recipient_type','total_recipients','sent_count','failed_count','status','approval_status','initiated_by','initiated_by_username','approved_by','approved_by_username','approved_at','custom_households','sent_at','created_at']
        read_only_fields = ['sms_id','total_recipients','sent_count','failed_count','status','approval_status','initiated_by','approved_by','approved_at','sent_at','created_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # lazy import to avoid circular
        from households.models import Household
        self.fields['custom_households'].queryset = Household.objects.filter(is_archived=False)

class SmsLogSerializer(serializers.ModelSerializer):
    sms_subject = serializers.CharField(source='sms.subject', read_only=True)
    household_number = serializers.CharField(source='household.household_number', read_only=True, default=None)
    class Meta:
        model = SmsLog
        fields = ['log_id','sms','sms_subject','household','household_number','contact_number','delivery_status','gateway_response','siren_fallback','sent_at']
        read_only_fields = fields
