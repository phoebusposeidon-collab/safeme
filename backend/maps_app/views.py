from rest_framework import viewsets, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.utils import timezone
from .models import HazardMap
from .serializers import HazardMapSerializer, HazardMapPublicSerializer
from core.utils import log_audit, get_client_ip

class HazardMapViewSet(viewsets.ModelViewSet):
    queryset = HazardMap.objects.select_related('barangay','uploaded_by').filter(is_archived=False)
    serializer_class = HazardMapSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'map_id'

    def get_queryset(self):
        qs = super().get_queryset()
        barangay = self.request.query_params.get('barangay')
        hazard_type = self.request.query_params.get('hazard_type')
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if hazard_type:
            qs = qs.filter(hazard_type=hazard_type)
        return qs

    def get_permissions(self):
        if self.action in ['list','retrieve']:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        user = self.request.user
        if user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can upload hazard maps")
        obj = serializer.save(uploaded_by=user)
        log_audit(user, 'Create', 'hazard_maps', obj.map_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        user = self.request.user
        if user.role not in ['Barangay Secretary','BDRRMC Chairperson'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can update maps")
        obj = serializer.save()
        log_audit(user, 'Update', 'hazard_maps', obj.map_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        user = self.request.user
        if user.role not in ['Barangay Secretary'] and not user.is_superuser:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only Secretary can archive")
        instance.is_archived=True
        instance.archived_at=timezone.now()
        instance.save()
        log_audit(user, 'Archive', 'hazard_maps', instance.map_id, get_client_ip(self.request))

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_maps(request):
    qs = HazardMap.objects.filter(is_archived=False).select_related('barangay')
    barangay = request.query_params.get('barangay')
    hazard_type = request.query_params.get('hazard_type')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    if hazard_type:
        qs = qs.filter(hazard_type=hazard_type)
    # also filter by barangay name
    barangay_name = request.query_params.get('barangay_name')
    if barangay_name:
        qs = qs.filter(barangay__name__icontains=barangay_name)
    return Response(HazardMapPublicSerializer(qs, many=True).data)
