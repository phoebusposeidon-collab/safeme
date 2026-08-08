from rest_framework import viewsets, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import Barangay, Disaster, AuditLog
from .serializers import BarangaySerializer, DisasterSerializer, AuditLogSerializer
from accounts.permissions import IsSecretaryOrChairOrAdmin

class BarangayViewSet(viewsets.ModelViewSet):
    queryset = Barangay.objects.all()
    serializer_class = BarangaySerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_permissions(self):
        if self.action in ['list','retrieve']:
            return [permissions.IsAuthenticated()]
        return [IsSecretaryOrChairOrAdmin()]

class DisasterViewSet(viewsets.ModelViewSet):
    queryset = Disaster.objects.all()
    serializer_class = DisasterSerializer
    permission_classes = [permissions.IsAuthenticated]

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related('user').all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_stats(request):
    from households.models import Household
    from evacuation.models import EvacuationCenter
    from announcements.models import Announcement
    from maps_app.models import HazardMap
    from core.models import Barangay
    data = {
        "barangays": Barangay.objects.count(),
        "households": Household.objects.filter(is_archived=False).count(),
        "centers": EvacuationCenter.objects.filter(is_archived=False).count(),
        "announcements": Announcement.objects.filter(is_archived=False, is_public=True).count(),
        "hazard_maps": HazardMap.objects.filter(is_archived=False).count(),
    }
    return Response(data)
