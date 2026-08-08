from django.urls import path
from .views import demographic_summary, vulnerability_stats, evacuation_center_logs, sms_transmission_report, zone_checklist, compliance_report

urlpatterns = [
    path('demographic/', demographic_summary, name='demographic'),
    path('vulnerability/', vulnerability_stats, name='vulnerability'),
    path('evacuation-centers/', evacuation_center_logs, name='evacuation-logs'),
    path('sms/', sms_transmission_report, name='sms-report'),
    path('zone-checklist/', zone_checklist, name='zone-checklist'),
    path('compliance/', compliance_report, name='compliance'),
]
