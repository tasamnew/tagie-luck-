from .models import AuditLog


def get_client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def log_action(*, actor=None, action, target=None, message='', request=None, metadata=None):
    target_type = ''
    target_id = ''
    if target is not None:
        target_type = target.__class__.__name__
        target_id = str(getattr(target, 'pk', ''))
    ip = None
    ua = ''
    if request is not None:
        ip = get_client_ip(request)
        ua = (request.META.get('HTTP_USER_AGENT') or '')[:1000]
        if actor is None and getattr(request, 'user', None) and request.user.is_authenticated:
            actor = request.user
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=target_id,
        message=message,
        ip_address=ip,
        user_agent=ua,
        metadata=metadata or {},
    )
