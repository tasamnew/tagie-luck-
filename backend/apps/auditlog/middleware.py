from django.utils.deprecation import MiddlewareMixin

class AuditLogMiddleware(MiddlewareMixin):
    """
    Lightweight middleware that attaches request.ip for audit helpers.
    We avoid logging every request to DB; explicit actions are logged via utils.log_action.
    """
    def process_request(self, request):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        request.client_ip = forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')
        return None
