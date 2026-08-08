from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Count, Q
from .models import Household, HouseholdMember, VulnerabilityIndicator
from .serializers import HouseholdSerializer, HouseholdCreateSerializer, HouseholdMemberSerializer, VulnerabilityIndicatorSerializer, VulnerabilityUpsertSerializer
from .cart_service import classify_household
from core.utils import log_audit, get_client_ip
from accounts.permissions import SECRETARY, MDRRMO, CHAIR, KAGAWAD, BHW, RESIDENT

def _can_view_household(user, household):
    if user.is_superuser:
        return True
    role = user.role
    if role == MDRRMO:
        return True
    if role == RESIDENT:
        return household.household_id == getattr(user.household, 'household_id', None) or household.contact_number == user.contact_number
    if role == BHW:
        return household.barangay_id == user.barangay_id and household.purok == user.assigned_purok
    # Secretary, Chair, Kagawad: barangay scoped
    if role in [SECRETARY, CHAIR, KAGAWAD]:
        return household.barangay_id == user.barangay_id
    return False

class HouseholdViewSet(viewsets.ModelViewSet):
    queryset = Household.objects.select_related('barangay','vulnerability','encoded_by').prefetch_related('members').filter(is_archived=False)
    serializer_class = HouseholdSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'household_id'

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        # filtering params
        barangay = self.request.query_params.get('barangay')
        purok = self.request.query_params.get('purok')
        priority = self.request.query_params.get('priority')
        search = self.request.query_params.get('search')
        is_archived = self.request.query_params.get('is_archived')
        if is_archived == 'true':
            qs = Household.objects.select_related('barangay','vulnerability','encoded_by').prefetch_related('members').filter(is_archived=True)
            # still scope
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if purok:
            qs = qs.filter(purok=purok)
        if priority:
            qs = qs.filter(evacuation_priority=priority)
        if search:
            qs = qs.filter(Q(household_number__icontains=search) | Q(head_of_family__icontains=search) | Q(contact_number__icontains=search) | Q(purok__icontains=search))
        # RBAC scoping
        if user.is_superuser:
            return qs
        role = user.role
        if role == MDRRMO:
            return qs  # sees both
        if role == RESIDENT:
            # only own household
            if user.household_id:
                return qs.filter(household_id=user.household_id)
            # fallback: filter by contact number if linked
            if user.contact_number:
                return qs.filter(contact_number=user.contact_number)
            return qs.none()
        if role == BHW:
            # restricted to assigned purok
            return qs.filter(barangay=user.barangay, purok=user.assigned_purok)
        if role in [SECRETARY, CHAIR, KAGAWAD]:
            return qs.filter(barangay=user.barangay)
        return qs

    def get_serializer_class(self):
        if self.action in ['create']:
            return HouseholdCreateSerializer
        return HouseholdSerializer

    def perform_create(self, serializer):
        household = serializer.save(encoded_by=self.request.user)
        # create default vulnerability if not supplied? expect vulnerability in request nested? We'll handle via separate endpoint, but also auto-create empty
        VulnerabilityIndicator.objects.get_or_create(household=household, defaults={'assessed_by': self.request.user})
        # Run CART automatically
        self._run_cart(household)
        log_audit(self.request.user, 'Create', 'households', household.household_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        household = serializer.save()
        # re-run CART if needed (vulnerability may have changed elsewhere, but also here if household fields changed total_members etc)
        self._run_cart(household)
        log_audit(self.request.user, 'Update', 'households', household.household_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        # soft delete
        instance.is_archived = True
        instance.archived_at = timezone.now()
        instance.save()
        log_audit(self.request.user, 'Archive', 'households', instance.household_id, get_client_ip(self.request))

    def _run_cart(self, household):
        try:
            try:
                ind = household.vulnerability
            except VulnerabilityIndicator.DoesNotExist:
                ind = VulnerabilityIndicator.objects.create(household=household, assessed_by=self.request.user if hasattr(self,'request') else None)
            label, score = classify_household(ind)
            household.evacuation_priority = label
            household.priority_score = score
            household.save(update_fields=['evacuation_priority','priority_score'])
        except Exception as e:
            # log but don't fail
            print(f"CART error: {e}")

    @action(detail=True, methods=['get','put','patch'], url_path='vulnerability')
    def vulnerability(self, request, household_id=None):
        household = self.get_object()
        user = request.user
        # BHW can only update health indicators; check
        if request.method == 'GET':
            try:
                ind = household.vulnerability
            except VulnerabilityIndicator.DoesNotExist:
                return Response({"detail": "No vulnerability record"}, status=404)
            return Response(VulnerabilityIndicatorSerializer(ind).data)
        # PUT/PATCH
        data = request.data
        # RBAC: BHW can only update health fields in assigned purok, Secretary/Kagawad can update all, others read-only
        role = user.role
        allowed = False
        if role == SECRETARY:
            allowed = True
        elif role == KAGAWAD:
            allowed = True
        elif role == BHW:
            # BHW restricted to health indicators only and assigned purok already enforced via get_object scoping
            # define health fields
            health_fields = {'has_senior_citizen','has_pwd','has_pregnant_member','has_child','has_solo_parent'}
            # if request contains non-health fields, reject
            non_health = set(data.keys()) - health_fields - {'household'}
            # But also allow BHW to view; for update, reject if non-health present
            if non_health and not user.is_superuser:
                # silently filter? but spec says restricted to health indicators only, so we enforce
                # allow if they only sent health fields; otherwise error
                if any(k in non_health for k in data.keys() if k not in health_fields):
                    return Response({"detail": "BHW can only update health-related vulnerability indicators"}, status=403)
            allowed = household.purok == user.assigned_purok
        elif role == CHAIR:
            allowed = False  # read-only per spec
            return Response({"detail": "Chairperson has read-only access to vulnerability"}, status=403)
        elif role == MDRRMO:
            return Response({"detail": "MDRRMO has read-only access"}, status=403)
        elif role == RESIDENT:
            return Response({"detail": "Residents cannot edit vulnerability"}, status=403)
        elif user.is_superuser:
            allowed = True
        if not allowed:
            return Response({"detail": "Not allowed to update vulnerability"}, status=403)

        # Upsert
        ser = VulnerabilityUpsertSerializer(data=data, partial=True)
        ser.is_valid(raise_exception=True)
        ind, created = VulnerabilityIndicator.objects.get_or_create(household=household, defaults={**ser.validated_data, 'assessed_by': user})
        if not created:
            for k,v in ser.validated_data.items():
                setattr(ind, k, v)
            ind.assessed_by = user
            ind.save()
        # Re-run CART automatically
        label, score = classify_household(ind)
        household.evacuation_priority = label
        household.priority_score = score
        household.save(update_fields=['evacuation_priority','priority_score'])
        log_audit(user, 'Update' if not created else 'Create', 'vulnerability_indicators', ind.indicator_id, get_client_ip(request))
        return Response({
            "vulnerability": VulnerabilityIndicatorSerializer(ind).data,
            "household": HouseholdSerializer(household).data
        })

    @action(detail=False, methods=['get'], url_path='dashboard')
    def dashboard(self, request):
        qs = self.get_queryset()
        stats = {
            "total": qs.count(),
            "high": qs.filter(evacuation_priority='High').count(),
            "medium": qs.filter(evacuation_priority='Medium').count(),
            "low": qs.filter(evacuation_priority='Low').count(),
            "unclassified": qs.filter(evacuation_priority__isnull=True).count(),
            "by_purok": list(qs.values('purok').annotate(count=Count('household_id')).order_by('purok')),
            "by_barangay": list(qs.values('barangay__name').annotate(count=Count('household_id'))),
        }
        # priority lists for quickly prioritizing evacuation
        return Response(stats)

    @action(detail=True, methods=['post'], url_path='restore')
    def restore(self, request, household_id=None):
        # allow secretary to restore archived
        obj = Household.objects.get(household_id=household_id)
        if request.user.role not in [SECRETARY, 'BDRRMC Chairperson'] and not request.user.is_superuser:
            return Response({"detail": "Not allowed"}, status=403)
        obj.is_archived = False
        obj.archived_at = None
        obj.save()
        log_audit(request.user, 'Restore', 'households', obj.household_id, get_client_ip(request))
        return Response(HouseholdSerializer(obj).data)

class HouseholdMemberViewSet(viewsets.ModelViewSet):
    queryset = HouseholdMember.objects.select_related('household').filter(is_archived=False)
    serializer_class = HouseholdMemberSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'member_id'

    def get_queryset(self):
        qs = super().get_queryset()
        household_id = self.request.query_params.get('household')
        if household_id:
            qs = qs.filter(household_id=household_id)
        # scope by household RBAC
        user = self.request.user
        if user.is_superuser or user.role == MDRRMO:
            return qs
        if user.role == RESIDENT:
            if user.household_id:
                return qs.filter(household_id=user.household_id)
            return qs.none()
        if user.role == BHW:
            return qs.filter(household__barangay=user.barangay, household__purok=user.assigned_purok)
        if user.role in [SECRETARY, CHAIR, KAGAWAD]:
            return qs.filter(household__barangay=user.barangay)
        return qs.none()

    def perform_create(self, serializer):
        obj = serializer.save()
        # update household total_members
        household = obj.household
        household.total_members = household.members.filter(is_archived=False).count()
        household.save(update_fields=['total_members'])
        # auto update vulnerability flags based on members?
        self._sync_vulnerability(household)
        # re-run CART
        try:
            from .cart_service import classify_household
            ind = household.vulnerability
            label, score = classify_household(ind)
            household.evacuation_priority = label
            household.priority_score = score
            household.save(update_fields=['evacuation_priority','priority_score'])
        except:
            pass
        log_audit(self.request.user, 'Create', 'household_members', obj.member_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        obj = serializer.save()
        self._sync_vulnerability(obj.household)
        try:
            from .cart_service import classify_household
            ind = obj.household.vulnerability
            label, score = classify_household(ind)
            obj.household.evacuation_priority = label
            obj.household.priority_score = score
            obj.household.save(update_fields=['evacuation_priority','priority_score'])
        except:
            pass
        log_audit(self.request.user, 'Update', 'household_members', obj.member_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        instance.is_archived = True
        instance.archived_at = timezone.now()
        instance.save()
        # update total
        household = instance.household
        household.total_members = household.members.filter(is_archived=False).count()
        household.save(update_fields=['total_members'])
        self._sync_vulnerability(household)
        log_audit(self.request.user, 'Archive', 'household_members', instance.member_id, get_client_ip(self.request))

    def _sync_vulnerability(self, household):
        # Sync vulnerability booleans from members
        try:
            ind = household.vulnerability
        except:
            from .models import VulnerabilityIndicator
            ind = VulnerabilityIndicator.objects.create(household=household)
        members = household.members.filter(is_archived=False)
        ind.has_senior_citizen = members.filter(is_senior_citizen=True).exists()
        ind.has_pwd = members.filter(is_pwd=True).exists()
        ind.has_pregnant_member = members.filter(is_pregnant=True).exists()
        ind.has_child = members.filter(is_child=True).exists()
        # solo parent is not derivable; keep manual
        ind.save()

class VulnerabilityViewSet(viewsets.ModelViewSet):
    queryset = VulnerabilityIndicator.objects.select_related('household','assessed_by').all()
    serializer_class = VulnerabilityIndicatorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == MDRRMO:
            return qs
        if user.role == RESIDENT:
            if user.household_id:
                return qs.filter(household_id=user.household_id)
            return qs.none()
        if user.role == BHW:
            return qs.filter(household__barangay=user.barangay, household__purok=user.assigned_purok)
        if user.role in [SECRETARY, CHAIR, KAGAWAD]:
            return qs.filter(household__barangay=user.barangay)
        return qs.none()
