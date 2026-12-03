from django.conf import settings
from django.utils.http import url_has_allowed_host_and_scheme

from testportal.models import Suite


class ReturnToReferrerMixin:
    """Form view context plus a success URL that returns to the referring page.

    The referrer is posted back from a hidden form field, so it is only
    followed when it points at this site; anything else goes to the home page.
    """

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['suites'] = Suite.objects.filter(active=True)
        context['referrer'] = self.request.META.get('HTTP_REFERER')
        return context

    def get_success_url(self):
        referrer = self.request.POST.get('referrer')
        # The form template renders a missing referrer as the string 'None'.
        if referrer in (None, '', 'None'):
            return '/'
        allowed_hosts = {self.request.get_host(), *settings.ALLOWED_HOSTS}
        if url_has_allowed_host_and_scheme(referrer, allowed_hosts=allowed_hosts,
                                           require_https=self.request.is_secure()):
            return referrer
        return '/'
