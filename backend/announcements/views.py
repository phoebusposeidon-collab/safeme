from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from django.utils import timezone
from django.db import models
from .models import Announcement, AnnouncementCategory, SmsNotification, SmsLog
from .serializers import AnnouncementSerializer, SmsNotificationSerializer, SmsLogSerializer
from core.utils import log_audit, get_client_ip
from .sms_gateway import get_gateway

class AnnouncementViewSet(viewsets.ModelViewSet):
    queryset = Announcement.objects.select_related('barangay','posted_by').prefetch_related('categories').filter(is_archived=False)
    serializer_class = AnnouncementSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'announcement_id'

    def get_permissions(self):
        if self.action in ['list','retrieve']:
            return [permissions.IsAuthenticated()]
        # create/update/archive only Secretary (and Chair during disaster)
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = super().get_queryset()
        barangay = self.request.query_params.get('barangay')
        is_public = self.request.query_params.get('is_public')
        category = self.request.query_params.get('category')
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if is_public is not None:
            qs = qs.filter(is_public=(is_public.lower()=='true'))
        if category:
            qs = qs.filter(categories__category=category)
        # scoping: MDRRMO sees all, others scoped but can see public from both?
        user = self.request.user
        if user.is_superuser or user.role == 'MDRRMO Officer':
            return qs
        # For announcements, allow viewing public from both barangays + private of own barangay
        # We'll just return qs filtered as above; if no barangay filter, limit to own + public
        if not barangay:
            if user.barangay_id:
                # show own barangay + public from both? Spec says scope relevant
                # For simplicity: show all public + own barangay private
                from django.db.models import Q
                qs = qs.filter(Q(barangay=user.barangay) | Q(is_public=True))
        return qs.distinct()

    def perform_create(self, serializer):
        user = self.request.user
        if user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary/Chair can create announcements")
        ann = serializer.save(posted_by=user)
        # handle categories
        cats = self.request.data.get('category_list') or self.request.data.get('categories') or []
        if isinstance(cats, list):
            for c in cats:
                cat_val = c if isinstance(c, str) else c.get('category')
                if cat_val in ['Advisory','Alert','Informational','Emergency']:
                    AnnouncementCategory.objects.create(announcement=ann, category=cat_val)
        log_audit(user, 'Create', 'announcements', ann.announcement_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        user = self.request.user
        if user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary/Chair can update announcements")
        obj = serializer.save()
        log_audit(user, 'Update', 'announcements', obj.announcement_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        user = self.request.user
        if user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can archive")
        instance.is_archived = True
        instance.archived_at = timezone.now()
        instance.save()
        log_audit(user, 'Archive', 'announcements', instance.announcement_id, get_client_ip(self.request))

    @action(detail=True, methods=['post'], url_path='restore')
    def restore(self, request, announcement_id=None):
        obj = Announcement.objects.get(announcement_id=announcement_id)
        if request.user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not request.user.is_superuser:
            return Response({"detail":"Not allowed"}, status=403)
        obj.is_archived=False
        obj.archived_at=None
        obj.save()
        log_audit(request.user, 'Restore', 'announcements', obj.announcement_id, get_client_ip(request))
        return Response(AnnouncementSerializer(obj).data)

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_announcements(request):
    now = timezone.now()
    qs = Announcement.objects.filter(is_archived=False, is_public=True).select_related('barangay').prefetch_related('categories').order_by('-published_at')
    barangay = request.query_params.get('barangay')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    qs = qs.filter(models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=now))
    data = AnnouncementSerializer(qs, many=True).data
    return Response(data)

class SmsNotificationViewSet(viewsets.ModelViewSet):
    queryset = SmsNotification.objects.select_related('barangay','initiated_by','approved_by').prefetch_related('custom_households').filter(is_archived=False)
    serializer_class = SmsNotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'sms_id'

    def get_queryset(self):
        qs = super().get_queryset()
        barangay = self.request.query_params.get('barangay')
        status_q = self.request.query_params.get('status')
        approval = self.request.query_params.get('approval_status')
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if status_q:
            qs = qs.filter(status=status_q)
        if approval:
            qs = qs.filter(approval_status=approval)
        user = self.request.user
        if user.is_superuser or user.role == 'MDRRMO Officer':
            return qs
        if user.barangay_id:
            qs = qs.filter(barangay=user.barangay)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if user.role not in ['Barangay Secretary'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can stage SMS broadcasts")
        # recipient_type validation
        obj = serializer.save(initiated_by=user, approval_status='Pending', status='Pending')
        # calculate total_recipients preview (not yet sent)
        self._calc_recipients(obj)
        log_audit(user, 'Create', 'sms_notifications', obj.sms_id, get_client_ip(self.request))

    def _calc_recipients(self, sms):
        from households.models import Household
        qs = Household.objects.filter(barangay=sms.barangay, is_archived=False)
        if sms.recipient_type == 'High':
            qs = qs.filter(evacuation_priority='High')
        elif sms.recipient_type == 'Medium':
            qs = qs.filter(evacuation_priority='Medium')
        elif sms.recipient_type == 'Low':
            qs = qs.filter(evacuation_priority='Low')
        elif sms.recipient_type == 'Custom':
            # custom_households m2m
            qs = sms.custom_households.filter(is_archived=False)
        elif sms.recipient_type == 'All':
            pass
        sms.total_recipients = qs.count()
        sms.save(update_fields=['total_recipients'])

    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, sms_id=None):
        sms = self.get_object()
        user = request.user
        if user.role not in ['BDRRMC Chairperson'] and not user.is_superuser:
            return Response({"detail": "Only BDRRMC Chairperson can approve SMS"}, status=403)
        if sms.approval_status != 'Pending':
            return Response({"detail": f"Already {sms.approval_status}"}, status=400)
        sms.approval_status = 'Approved'
        sms.approved_by = user
        sms.approved_at = timezone.now()
        sms.save(update_fields=['approval_status','approved_by','approved_at'])
        # Now trigger gateway send
        result = self._send_sms(sms)
        log_audit(user, 'Update', 'sms_notifications', sms.sms_id, get_client_ip(request))
        return Response({"detail": "Approved and sent", "result": result, "sms": SmsNotificationSerializer(sms).data})

    @action(detail=True, methods=['post'], url_path='deny')
    def deny(self, request, sms_id=None):
        sms = self.get_object()
        user = request.user
        if user.role not in ['BDRRMC Chairperson'] and not user.is_superuser:
            return Response({"detail": "Only Chairperson can deny"}, status=403)
        if sms.approval_status != 'Pending':
            return Response({"detail": f"Already {sms.approval_status}"}, status=400)
        sms.approval_status = 'Denied'
        sms.approved_by = user
        sms.approved_at = timezone.now()
        sms.status = 'Failed'
        sms.save(update_fields=['approval_status','approved_by','approved_at','status'])
        log_audit(user, 'Update', 'sms_notifications', sms.sms_id, get_client_ip(request))
        return Response(SmsNotificationSerializer(sms).data)

    def _send_sms(self, sms):
        from households.models import Household
        gateway = get_gateway()
        # Determine recipients
        if sms.recipient_type == 'Custom':
            households = sms.custom_households.filter(is_archived=False)
        else:
            qs = Household.objects.filter(barangay=sms.barangay, is_archived=False)
            if sms.recipient_type != 'All':
                qs = qs.filter(evacuation_priority=sms.recipient_type)
            households = qs

        sent = 0
        failed = 0
        siren = 0
        for hh in households:
            contact = hh.contact_number or ""
            # check if empty -> siren fallback flag
            res = gateway.send(contact, sms.message_body)
            delivery = 'Delivered' if res['success'] else 'Failed'
            siren_flag = res.get('siren_fallback', False) or not contact
            if siren_flag:
                siren += 1
                delivery = 'Failed'
            else:
                if res['success']:
                    sent += 1
                else:
                    failed += 1
            SmsLog.objects.create(
                sms=sms,
                household=hh,
                contact_number=contact or 'NO NUMBER',
                delivery_status=delivery,
                gateway_response=res['response'],
                siren_fallback=siren_flag
            )
        sms.sent_count = sent
        sms.failed_count = failed + siren  # siren flags count as failed for gateway but flagged
        if sent > 0 and failed + siren == 0:
            sms.status = 'Sent'
        elif sent > 0:
            sms.status = 'Partially Sent'
        else:
            sms.status = 'Failed'
        sms.sent_at = timezone.now()
        sms.save(update_fields=['sent_count','failed_count','status','sent_at'])
        return {"total": households.count(), "sent": sent, "failed": failed, "siren_fallback": siren, "status": sms.status}

class SmsLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SmsLog.objects.select_related('sms','household').all()
    serializer_class = SmsLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'log_id'

    def get_queryset(self):
        qs = super().get_queryset()
        sms_id = self.request.query_params.get('sms')
        status_q = self.request.query_params.get('delivery_status')
        barangay = self.request.query_params.get('barangay')
        if sms_id:
            qs = qs.filter(sms_id=sms_id)
        if status_q:
            qs = qs.filter(delivery_status=status_q)
        if barangay:
            qs = qs.filter(sms__barangay_id=barangay)
        user = self.request.user
        if user.is_superuser or user.role == 'MDRRMO Officer':
            return qs
        if user.barangay_id:
            qs = qs.filter(sms__barangay=user.barangay)
        return qs
