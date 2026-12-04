import re

from django import template
from django.template.defaultfilters import stringfilter

import markdown as md
import nh3

register = template.Library()

_ALLOWED_ATTRIBUTES = {tag: set(attrs) for tag, attrs in nh3.ALLOWED_ATTRIBUTES.items()}
_ALLOWED_ATTRIBUTES.setdefault('code', set()).add('class')
_CODE_LANGUAGE_CLASS = re.compile(r'language-[\w+#.-]+')


def _keep_only_language_classes(element, attribute, value):
    if element == 'code' and attribute == 'class' and not _CODE_LANGUAGE_CLASS.fullmatch(value):
        return None
    return value


@register.filter(name='markdown')
@stringfilter
def markdown(value):
    html = md.markdown(value, extensions=['markdown.extensions.fenced_code'])
    return nh3.clean(html, attributes=_ALLOWED_ATTRIBUTES, attribute_filter=_keep_only_language_classes)
