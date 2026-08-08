from rest_framework import viewsets, status, permissions
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login
from django.utils import timezone
from .models import User, UserAddress, EmergencyContact
from .serializers import (
    UserSerializer, UserCreateSerializer, UserUpdateSerializer,
    SelfUpdateSerializer, ChangePasswordSerializer, LoginSerializer,
    UserAddressSerializer, EmergencyContactSerializer
)
from .permissions import IsSecretary, IsSecretaryOrChairOrAdmin
from core.utils import log_audit, get_client_ip

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login_view(request):
    ser = LoginSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    user = authenticate(username=ser.validated_data['username'], password=ser.validated_data['password'])
    if not user:
        return Response({"detail": "Invalid credentials"}, status=401)
    if user.status != 'Active':
        return Response({"detail": f"Account status: {user.status}"}, status=403)
    token, _ = Token.objects.get_or_create(user=user)
    log_audit(user, 'Login', 'users', user.user_id, get_client_ip(request))
    return Response({
        "token": token.key,
        "user": UserSerializer(user).data
    })

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout_view(request):
    try:
        request.user.auth_token.delete()
    except:
        pass
    return Response({"detail": "Logged out"})

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def me_view(request):
    return Response(UserSerializer(request.user).data)

@api_view(['PATCH'])
@permission_classes([permissions.IsAuthenticated])
def me_update(request):
    ser = SelfUpdateSerializer(request.user, data=request.data, partial=True)
    ser.is_valid(raise_exception=True)
    ser.save()
    log_audit(request.user, 'Update', 'users', request.user.user_id, get_client_ip(request))
    return Response(UserSerializer(request.user).data)

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def change_password_view(request):
    ser = ChangePasswordSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    user = request.user
    # if old_password provided, verify
    if ser.validated_data.get('old_password'):
        if not user.check_password(ser.validated_data['old_password']):
            return Response({"detail": "Old password incorrect"}, status=400)
    user.set_password(ser.validated_data['new_password'])
    user.save()
    # recreate token
    Token.objects.filter(user=user).delete()
    token = Token.objects.create(user=user)
    log_audit(user, 'Update', 'users', user.user_id, get_client_ip(request))
    return Response({"detail": "Password changed", "token": token.key})

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def password_reset_view(request):
    # Generates new password and returns it (mock sending to contact)
    username = request.data.get('username')
    contact_number = request.data.get('contact_number')
    if not username:
        return Response({"detail": "username required"}, status=400)
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return Response({"detail": "User not found"}, status=404)
    # In real, would verify contact_number matches
    import secrets, string
    new_pass = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10))
    user.set_password(new_pass)
    user.save()
    Token.objects.filter(user=user).delete()
    # mock sending via contact channel - just log
    log_audit(None, 'Update', 'users', user.user_id, get_client_ip(request))
    return Response({"detail": f"Password reset. New password sent to registered contact ({user.contact_number})", "new_password": new_pass})

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related('barangay','household').all()
    serializer_class = UserSerializer
    lookup_field = 'user_id'

    def get_permissions(self):
        if self.action in ['list','retrieve']:
            return [permissions.IsAuthenticated()]
        # create/update/destroy only secretary
        return [permissions.IsAuthenticated(), IsSecretaryOrChairOrAdmin()]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action in ['update','partial_update']:
            return UserUpdateSerializer
        return UserSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        # MDRRMO sees all; secretary sees own barangay + maybe; others see limited
        # For admin view: filter by query params
        barangay = self.request.query_params.get('barangay')
        role = self.request.query_params.get('role')
        status_q = self.request.query_params.get('status')
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        if role:
            qs = qs.filter(role=role)
        if status_q:
            qs = qs.filter(status=status_q)
        # scoping: non-MDRRMO/non-secretary cannot list all users
        if not user.is_superuser and user.role not in ['Barangay Secretary','MDRRMO Officer','BDRRMC Chairperson'] and self.action == 'list':
            # BHW/Kagawad/Resident can only see self? return self only
            qs = qs.filter(user_id=user.user_id)
        elif not user.is_superuser and user.role == 'Barangay Secretary' and not user.is_superuser:
            # secretary sees own barangay users
            if user.barangay_id:
                qs = qs.filter(barangay=user.barangay)
        return qs

    def perform_create(self, serializer):
        # Validate required fields
        user = serializer.save()
        log_audit(self.request.user, 'Create', 'users', user.user_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        user = serializer.save()
        log_audit(self.request.user, 'Update', 'users', user.user_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        # soft delete -> archive
        instance.status = 'Archived'
        instance.is_active = False
        instance.save()
        log_audit(self.request.user, 'Archive', 'users', instance.user_id, get_client_ip(self.request))

    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, user_id=None):
        obj = self.get_object()
        obj.status = 'Active'
        obj.is_active = True
        obj.save()
        log_audit(request.user, 'Update', 'users', obj.user_id, get_client_ip(request))
        return Response(UserSerializer(obj).data)

    @action(detail=True, methods=['post'], url_path='deactivate')
    def deactivate(self, request, user_id=None):
        obj = self.get_object()
        obj.status = 'Inactive'
        obj.is_active = False
        obj.save()
        log_audit(request.user, 'Archive', 'users', obj.user_id, get_client_ip(request))
        return Response(UserSerializer(obj).data)

class UserAddressViewSet(viewsets.ModelViewSet):
    queryset = UserAddress.objects.select_related('user').all()
    serializer_class = UserAddressSerializer
    permission_classes = [permissions.IsAuthenticated]

class EmergencyContactViewSet(viewsets.ModelViewSet):
    queryset = EmergencyContact.objects.select_related('barangay').all()
    serializer_class = EmergencyContactSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset().filter(is_archived=False)
        barangay = self.request.query_params.get('barangay')
        if barangay:
            qs = qs.filter(barangay_id=barangay)
        # scoping: MDRRMO sees all, others scoped
        user = self.request.user
        if not user.is_superuser and user.role != 'MDRRMO Officer' and user.barangay_id:
            # allow viewing own barangay plus maybe all? But spec says contacts per barangay
            # show filtered if query, else own
            if not barangay:
                qs = qs.filter(barangay=user.barangay)
        return qs

    def get_permissions(self):
        if self.action in ['list','retrieve']:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), IsSecretaryOrChairOrAdmin()]

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(self.request.user, 'Create', 'emergency_contacts', obj.contact_id, get_client_ip(self.request))

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(self.request.user, 'Update', 'emergency_contacts', obj.contact_id, get_client_ip(self.request))

    def perform_destroy(self, instance):
        from django.utils import timezone
        instance.is_archived = True
        instance.archived_at = timezone.now()
        instance.save()
        log_audit(self.request.user, 'Archive', 'emergency_contacts', instance.contact_id, get_client_ip(self.request))
