from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Count, Q
from django.utils import timezone

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def demographic_summary(request):
    from households.models import Household
    qs = Household.objects.filter(is_archived=False)
    user = request.user
    # scope
    if not user.is_superuser and user.role != 'MDRRMO Officer':
        if user.barangay_id:
            qs = qs.filter(barangay=user.barangay)
        if user.role == 'Barangay Healthworker' and user.assigned_purok:
            qs = qs.filter(purok=user.assigned_purok)
        if user.role == 'Resident' and user.household_id:
            qs = qs.filter(household_id=user.household_id)
    barangay = request.query_params.get('barangay')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    data = {
        "total_households": qs.count(),
        "total_members": sum(h.total_members for h in qs),
        "by_barangay": list(qs.values('barangay__name').annotate(count=Count('household_id'), members=Count('total_members'))),
        "by_purok": list(qs.values('purok').annotate(count=Count('household_id')) .order_by('purok')),
        "by_priority": list(qs.values('evacuation_priority').annotate(count=Count('household_id'))),
    }
    return Response(data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def vulnerability_stats(request):
    from households.models import VulnerabilityIndicator, Household
    from core.models import Barangay
    user = request.user
    qs = Household.objects.filter(is_archived=False).select_related('vulnerability','barangay')
    if not user.is_superuser and user.role != 'MDRRMO Officer':
        if user.barangay_id:
            qs = qs.filter(barangay=user.barangay)
        if user.role == 'Barangay Healthworker' and user.assigned_purok:
            qs = qs.filter(purok=user.assigned_purok)
    barangay = request.query_params.get('barangay')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    # counts per vulnerability
    stats = {
        "total": qs.count(),
        "high": qs.filter(evacuation_priority='High').count(),
        "medium": qs.filter(evacuation_priority='Medium').count(),
        "low": qs.filter(evacuation_priority='Low').count(),
        "vulnerable_sectors": {
            "senior": VulnerabilityIndicator.objects.filter(household__in=qs, has_senior_citizen=True).count(),
            "pwd": VulnerabilityIndicator.objects.filter(household__in=qs, has_pwd=True).count(),
            "pregnant": VulnerabilityIndicator.objects.filter(household__in=qs, has_pregnant_member=True).count(),
            "child": VulnerabilityIndicator.objects.filter(household__in=qs, has_child=True).count(),
            "solo_parent": VulnerabilityIndicator.objects.filter(household__in=qs, has_solo_parent=True).count(),
        },
        "hazard_exposure": {
            "flood": VulnerabilityIndicator.objects.filter(household__in=qs, flood_prone=True).count(),
            "storm_surge": VulnerabilityIndicator.objects.filter(household__in=qs, storm_surge_prone=True).count(),
            "landslide": VulnerabilityIndicator.objects.filter(household__in=qs, landslide_prone=True).count(),
            "coastal": VulnerabilityIndicator.objects.filter(household__in=qs, coastal_zone=True).count(),
            "high_zone": VulnerabilityIndicator.objects.filter(household__in=qs, hazard_zone='High').count(),
        },
        "by_purok": list(qs.values('purok').annotate(total=Count('household_id'), high=Count('household_id', filter=Q(evacuation_priority='High')))),
    }
    return Response(stats)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def evacuation_center_logs(request):
    from evacuation.models import EvacuationCenter, EvacuationRecord
    user = request.user
    qs = EvacuationCenter.objects.filter(is_archived=False)
    if not user.is_superuser and user.role != 'MDRRMO Officer' and user.barangay_id:
        qs = qs.filter(barangay=user.barangay)
    barangay = request.query_params.get('barangay')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    data = []
    for c in qs.select_related('barangay'):
        records = EvacuationRecord.objects.filter(center=c).count()
        data.append({
            "center_id": str(c.center_id),
            "name": c.name,
            "barangay": c.barangay.name,
            "capacity": c.capacity,
            "current_occupancy": c.current_occupancy,
            "available": c.available_space,
            "occupancy_rate": c.occupancy_rate,
            "status": c.status,
            "records": records,
        })
    return Response({"centers": data, "total_centers": len(data)})

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sms_transmission_report(request):
    from announcements.models import SmsNotification
    user = request.user
    qs = SmsNotification.objects.filter(is_archived=False)
    if not user.is_superuser and user.role != 'MDRRMO Officer' and user.barangay_id:
        qs = qs.filter(barangay=user.barangay)
    barangay = request.query_params.get('barangay')
    if barangay:
        qs = qs.filter(barangay_id=barangay)
    data = {
        "total_broadcasts": qs.count(),
        "pending": qs.filter(approval_status='Pending').count(),
        "approved": qs.filter(approval_status='Approved').count(),
        "denied": qs.filter(approval_status='Denied').count(),
        "sent": qs.filter(status='Sent').count(),
        "partially_sent": qs.filter(status='Partially Sent').count(),
        "total_recipients": sum(s.total_recipients for s in qs),
        "total_sent": sum(s.sent_count for s in qs),
        "total_failed": sum(s.failed_count for s in qs),
        "recent": list(qs.order_by('-created_at').values('sms_id','subject','recipient_type','approval_status','status','total_recipients','sent_count','failed_count','created_at')[:10])
    }
    return Response(data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def zone_checklist(request):
    """BHW zone-specific vulnerable-sector checklists"""
    from households.models import Household
    user = request.user
    purok = request.query_params.get('purok') or getattr(user, 'assigned_purok', None)
    barangay = request.query_params.get('barangay') or getattr(user.barangay_id, '__str__', lambda: None)()
    qs = Household.objects.filter(is_archived=False).select_related('vulnerability','barangay')
    if user.role == 'Barangay Healthworker' and user.assigned_purok:
        qs = qs.filter(barangay=user.barangay, purok=user.assigned_purok)
    else:
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if purok:
            qs = qs.filter(purok=purok)
    # vulnerable only
    vulnerable = qs.filter(Q(vulnerability__has_senior_citizen=True) | Q(vulnerability__has_pwd=True) | Q(vulnerability__has_pregnant_member=True) | Q(vulnerability__has_child=True))
    items = []
    for h in vulnerable.select_related('vulnerability')[:100]:
        v = getattr(h, 'vulnerability', None)
        flags = []
        if v:
            if v.has_senior_citizen: flags.append("Senior")
            if v.has_pwd: flags.append("PWD")
            if v.has_pregnant_member: flags.append("Pregnant")
            if v.has_child: flags.append("Child")
            if v.has_solo_parent: flags.append("Solo Parent")
        items.append({
            "household_number": h.household_number,
            "head": h.head_of_family,
            "purok": h.purok,
            "contact": h.contact_number,
            "priority": h.evacuation_priority,
            "score": float(h.priority_score) if h.priority_score else None,
            "flags": flags,
            "address": h.address,
        })
    return Response({"purok": purok, "count": len(items), "households": items})

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def compliance_report(request):
    """MDRRMO consolidated municipal compliance across both barangays"""
    from households.models import Household
    from evacuation.models import EvacuationCenter
    from announcements.models import Announcement, SmsNotification
    from core.models import Barangay
    qs_h = Household.objects.filter(is_archived=False)
    qs_c = EvacuationCenter.objects.filter(is_archived=False)
    data = {
        "generated_at": timezone.now(),
        "barangays": [],
        "municipal_totals": {
            "households": qs_h.count(),
            "high_priority": qs_h.filter(evacuation_priority='High').count(),
            "medium": qs_h.filter(evacuation_priority='Medium').count(),
            "low": qs_h.filter(evacuation_priority='Low').count(),
            "evacuation_centers": qs_c.count(),
            "total_capacity": sum(c.capacity for c in qs_c),
            "total_occupancy": sum(c.current_occupancy for c in qs_c),
            "announcements": Announcement.objects.filter(is_archived=False).count(),
            "sms_broadcasts": SmsNotification.objects.count(),
        }
    }
    for b in Barangay.objects.all():
        bh = qs_h.filter(barangay=b)
        bc = qs_c.filter(barangay=b)
        data["barangays"].append({
            "barangay": b.name,
            "households": bh.count(),
            "high": bh.filter(evacuation_priority='High').count(),
            "medium": bh.filter(evacuation_priority='Medium').count(),
            "low": bh.filter(evacuation_priority='Low').count(),
            "centers": bc.count(),
            "capacity": sum(c.capacity for c in bc),
            "occupancy": sum(c.current_occupancy for c in bc),
        })
    return Response(data)
