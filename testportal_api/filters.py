from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.exceptions import ValidationError
from rest_framework.settings import api_settings


class StrictFilterBackend(DjangoFilterBackend):
    """Reject unknown, repeated or empty query parameters instead of ignoring them.

    django-filter skips unknown and empty ones and keeps only the last of a
    repeated one, so a typo or an unset shell variable returns rows the caller
    didn't ask for, and a caller that then updates the first row changes the
    wrong record. The browsable API's filter form submits every field, blank or
    not, so blank values are still ignored there.

    Use it only on views that declare filterset_class or filterset_fields, with
    filters that each read a single query key (no range or multiple-choice filters).
    """

    def filter_queryset(self, request, queryset, view):
        filter_names = set(self.get_filterset_class(view, queryset).base_filters)
        allowed = filter_names | {api_settings.URL_FORMAT_OVERRIDE}
        from_browsable_form = request.accepted_renderer.format == 'api'
        errors = {}
        for name, values in request.query_params.lists():
            if name not in allowed:
                errors[name] = [f"Unknown filter. Use one of: {', '.join(sorted(filter_names))}."]
            elif len(values) > 1:
                errors[name] = ['Send this filter once.']
            elif not values[0].strip() and not from_browsable_form:
                errors[name] = ['This filter needs a value.']
        if errors:
            raise ValidationError(errors)
        return super().filter_queryset(request, queryset, view)
