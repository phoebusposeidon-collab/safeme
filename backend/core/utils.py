from .models import AuditLog

def log_audit(user, action, table_affected, record_id, ip_address=None):
    try:
        AuditLog.objects.create(
            user=user if user and user.is_authenticated else None,
            action=action,
            table_affected=table_affected,
            record_id=str(record_id),
            ip_address=ip_address
        )
    except Exception:
        pass

def get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')
