from pathlib import Path

from django.conf import settings
from django.shortcuts import render

from testportal.models import Suite

HELP_FILE = Path(__file__).resolve().parent.parent / 'help' / 'uploading-results-with-claude.md'


def help_view(request):
    # The base URL comes from settings, not the request: behind the proxy the
    # request reports plain http, and examples must not send tokens in clear.
    instructions = HELP_FILE.read_text(encoding='utf-8').replace('{{BASE_URL}}', settings.PUBLIC_BASE_URL)
    context = {
        'suites': Suite.objects.filter(active=True),
        'instructions': instructions,
    }
    return render(request, 'testportal/help_view.html', context)
