from django.contrib import admin
from .models import Barangay, Disaster, AuditLog

admin.site.register(Barangay)
admin.site.register(Disaster)
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('audit_id','user','action','table_affected','performed_at')
    readonly_fields = ('audit_id','user','action','table_affected','record_id','ip_address','performed_at')
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    def has_add_permission(self, request): return False
