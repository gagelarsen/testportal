from django import template
from django.template.defaultfilters import stringfilter

import markdown as md
import nh3

register = template.Library()

# nh3's defaults drop scripts, event handlers and javascript: URLs. Keep the
# class on <code> so fenced blocks keep their language-* hint.
_ALLOWED_ATTRIBUTES = {tag: set(attrs) for tag, attrs in nh3.ALLOWED_ATTRIBUTES.items()}
_ALLOWED_ATTRIBUTES.setdefault('code', set()).add('class')


@register.filter(name='markdown')
@stringfilter
def markdown(value):
    html = md.markdown(value, extensions=['markdown.extensions.fenced_code'])
    return nh3.clean(html, attributes=_ALLOWED_ATTRIBUTES)
