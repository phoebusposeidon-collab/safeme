from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, UserAddressViewSet, EmergencyContactViewSet, login_view, logout_view, me_view, me_update, change_password_view, password_reset_view

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')
router.register(r'user-addresses', UserAddressViewSet, basename='user-addresses')
router.register(r'emergency-contacts', EmergencyContactViewSet, basename='emergency-contacts')

urlpatterns = [
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('me/', me_view, name='me'),
    path('me/update/', me_update, name='me-update'),
    path('change-password/', change_password_view, name='change-password'),
    path('password-reset/', password_reset_view, name='password-reset'),
    path('', include(router.urls)),
]
