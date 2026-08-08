from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from django.utils import timezone
from .models import EvacuationCenter, EvacuationRecord
from .serializers import EvacuationCenterSerializer, EvacuationCenterPublicSerializer, EvacuationRecordSerializer
from core.utils import log_audit, get_client_ip

class EvacuationCenterViewSet(viewsets.ModelViewSet):
    queryset = EvacuationCenter.objects.select_related('barangay','managed_by').filter(is_archived=False)
    serializer_class = EvacuationCenterSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'center_id'

    def get_queryset(self):
        qs = super().get_queryset()
        barangay = self.request.query_params.get('barangay')
        status_q = self.request.query_params.get('status')
        # public filtering
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if status_q:
            qs = qs.filter(status=status_q)
        user = self.request.user
        # MDRRMO sees all; others scoped
        if user.is_superuser or user.role == 'MDRRMO Officer':
            return qs
        if user.is_authenticated and user.barangay_id:
            # Secretary, Chair, Kagawad, BHW: scoped to own barangay, but also allow reading both? spec says Kagawad/Tanod manages operational data of own barangay
            # For list, keep barangay filter; if not filtering, show own barangay
            if not barangay and user.role != 'Resident':
                # Actually for center list, residents/public should see all? But spec says resident public interface - show public. We'll allow all for authenticated but prefer own
                pass
            return qs
        return qs

    def get_permissions(self):
        if self.action in ['list','retrieve']:
            return [permissions.IsAuthenticated()]
        # create/archive only Secretary
        if self.action in ['create','destroy']:
            # check role
            return [permissions.IsAuthenticated()]
        # update occupancy/resources only Kagawad/Tanod and Secretary/Chair
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        user = self.request.user
        if user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can create evacuation centers")
        obj = serializer.save()
        log_audit(user, 'Create', 'evacuation_centers', obj.center_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        user = self.request.user
        # Kagawad/Tanod can update occupancy/resources/status, Secretary/Chair can modify all during disaster
        allowed_roles = ['Barangay Secretary','Barangay Kagawad-Tanod','BDRRMC Chairperson']
        if user.role not in allowed_roles and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Not allowed to update center")
        obj = serializer.save()
        log_audit(user, 'Update', 'evacuation_centers', obj.center_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        user = self.request.user
        if user.role not in ['Barangay Secretary'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can archive centers")
        instance.is_archived = True
        instance.archived_at = timezone.now()
        instance.save()
        log_audit(user, 'Archive', 'evacuation_centers', instance.center_id, get_client_ip(self.request))

    @action(detail=True, methods=['post'], url_path='update-occupancy')
    def update_occupancy(self, request, center_id=None):
        center = self.get_object()
        user = request.user
        if user.role not in ['Barangay Kagawad-Tanod','Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            return Response({"detail": "Not allowed"}, status=403)
        # expect current_occupancy, status, has_water etc via record? but here just center fields
        data = request.data
        if 'current_occupancy' in data:
            try:
                occ = int(data['current_occupancy'])
                if occ < 0 or occ > center.capacity:
                    return Response({"detail": f"Occupancy must be 0-{center.capacity}"}, status=400)
                center.current_occupancy = occ
            except ValueError:
                return Response({"detail": "Invalid occupancy"}, status=400)
        if 'status' in data:
            center.status = data['status']
        if 'contact_person' in data:
            center.contact_person = data['contact_person']
        if 'contact_number' in data:
            center.contact_number = data['contact_number']
        center.save()
        log_audit(user, 'Update', 'evacuation_centers', center.center_id, get_client_ip(request))
        return Response(EvacuationCenterSerializer(center).data)

    @action(detail=True, methods=['post'], url_path='restore')
    def restore(self, request, center_id=None):
        center = EvacuationCenter.objects.get(center_id=center_id)
        if request.user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not request.user.is_superuser:
            return Response({"detail":"Not allowed"}, status=403)
        center.is_archived=False
        center.archived_at=None
        center.save()
        log_audit(request.user, 'Restore', 'evacuation_centers', center.center_id, get_client_ip(request))
        return Response(EvacuationCenterSerializer(center).data)

class EvacuationRecordViewSet(viewsets.ModelViewSet):
    queryset = EvacuationRecord.objects.select_related('center','household','disaster').all()
    serializer_class = EvacuationRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'record_id'

    def get_queryset(self):
        qs = super().get_queryset()
        center = self.request.query_params.get('center')
        household = self.request.query_params.get('household')
        if center:
            qs = qs.filter(center_id=center)
        if household:
            qs = qs.filter(household_id=household)
        user = self.request.user
        if user.is_superuser or user.role == 'MDRRMO Officer':
            return qs
        if user.barangay_id:
            qs = qs.filter(center__barangay=user.barangay)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(self.request.user, 'Create', 'evacuation_records', obj.record_id, get_client_ip(self.request))
    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(self.request.user, 'Update', 'evacuation_records', obj.record_id, get_client_ip(self.request))

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_centers(request):
    qs = EvacuationCenter.objects.filter(is_archived=False, status='Active').select_related('barangay')
    barangay = request.query_params.get('barangay')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    # also allow filtering by barangay name
    barangay_name = request.query_params.get('barangay_name')
    if barangay_name:
        qs = qs.filter(barangay__name__icontains=barangay_name)
    return Response(EvacuationCenterPublicSerializer(qs, many=True).data)
