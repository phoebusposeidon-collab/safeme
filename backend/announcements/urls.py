from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AnnouncementViewSet, SmsNotificationViewSet, SmsLogViewSet, public_announcements

router = DefaultRouter()
router.register(r'announcements', AnnouncementViewSet, basename='announcements')
router.register(r'sms-notifications', SmsNotificationViewSet, basename='sms-notifications')
router.register(r'sms-logs', SmsLogViewSet, basename='sms-logs')

urlpatterns = [
    path('', include(router.urls)),
    path('public/announcements/', public_announcements, name='public-announcements'),
]
