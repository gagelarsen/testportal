from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from rest_framework.authtoken.models import Token

from testportal.models import Suite


@never_cache
@login_required
def api_token_view(request):
    # The key is shown only in this page's body: never in a URL or a flash
    # message, since message storage is a signed but readable cookie.
    if request.method == 'POST':
        with transaction.atomic():
            Token.objects.filter(user=request.user).delete()
            Token.objects.create(user=request.user)
        return redirect('testportal:api_token_view')

    context = {
        'suites': Suite.objects.filter(active=True),
        'token': Token.objects.filter(user=request.user).first(),
    }
    return render(request, 'testportal/api_token_view.html', context)
