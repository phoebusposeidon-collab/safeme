from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EvacuationCenterViewSet, EvacuationRecordViewSet, public_centers

router = DefaultRouter()
router.register(r'evacuation-centers', EvacuationCenterViewSet, basename='evacuation-centers')
router.register(r'evacuation-records', EvacuationRecordViewSet, basename='evacuation-records')

urlpatterns = [
    path('', include(router.urls)),
    path('public/evacuation-centers/', public_centers, name='public-centers'),
]
