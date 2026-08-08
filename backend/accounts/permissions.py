from rest_framework import permissions

# Role constants
SECRETARY = 'Barangay Secretary'
MDRRMO = 'MDRRMO Officer'
CHAIR = 'BDRRMC Chairperson'
KAGAWAD = 'Barangay Kagawad-Tanod'
BHW = 'Barangay Healthworker'
RESIDENT = 'Resident'

ALL_ROLES = [SECRETARY, MDRRMO, CHAIR, KAGAWAD, BHW, RESIDENT]

def user_role(user):
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'role', None)

class IsAuthenticatedAndActive(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.status == 'Active'

class IsSecretary(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == SECRETARY

class IsSecretaryOrChair(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) in [SECRETARY, CHAIR]

class IsSecretaryOrChairOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return user_role(request.user) in [SECRETARY, CHAIR]

class IsMDRRMO(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == MDRRMO

class IsBHW(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == BHW

class IsKagawad(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == KAGAWAD

class IsChair(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == CHAIR

class IsResident(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) == RESIDENT

class IsSecretaryOrKagawadOrChair(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and user_role(request.user) in [SECRETARY, KAGAWAD, CHAIR]

class ReadOnlyOrSecretary(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        return request.user.is_authenticated and user_role(request.user) == SECRETARY

# Helpers for queryset scoping
def scope_by_barangay(user, queryset):
    """MDRRMO sees all; others scoped to own barangay if set"""
    if not user.is_authenticated:
        return queryset.none()
    if user_role(user) == MDRRMO or user.is_superuser:
        return queryset
    if user.barangay_id:
        return queryset.filter(barangay=user.barangay)
    return queryset

def can_manage_household(user, household):
    if user.is_superuser:
        return True
    role = user_role(user)
    if role == SECRETARY:
        return household.barangay_id == user.barangay_id
    if role == KAGAWAD:
        return household.barangay_id == user.barangay_id
    if role == BHW:
        return household.barangay_id == user.barangay_id and household.purok == user.assigned_purok
    if role == CHAIR:
        return household.barangay_id == user.barangay_id
    return False
