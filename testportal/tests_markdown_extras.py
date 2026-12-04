from django.test import SimpleTestCase

from testportal.templatetags.markdown_extras import markdown


class MarkdownFilterSanitizingTests(SimpleTestCase):

    def test_script_blocks_are_removed(self):
        html = markdown('Before\n\n<script>alert(1)</script>\n\nAfter')

        self.assertNotIn('<script', html)
        self.assertNotIn('alert(1)', html)
        self.assertIn('After', html)

    def test_event_handler_attributes_are_removed(self):
        html = markdown('<img src="x" onerror="alert(1)">')

        self.assertNotIn('onerror', html)

    def test_javascript_links_lose_their_target(self):
        html = markdown('[click](javascript:alert(1))')

        self.assertNotIn('javascript:', html)
        self.assertIn('click', html)

    def test_ordinary_formatting_and_fenced_code_survive(self):
        source = (
            '# Title\n\n'
            '- one\n- two\n\n'
            'A **bold** [link](https://example.com/page).\n\n'
            '```python\nprint("hi")\n```\n'
        )

        html = markdown(source)

        self.assertIn('<h1>Title</h1>', html)
        self.assertIn('<li>one</li>', html)
        self.assertIn('<strong>bold</strong>', html)
        self.assertIn('href="https://example.com/page"', html)
        self.assertIn('<code class="language-python">', html)

    def test_code_keeps_only_language_classes(self):
        html = markdown('<code class="position-fixed vw-100 vh-100">Log in again</code>')

        self.assertNotIn('position-fixed', html)
        self.assertIn('<code>Log in again</code>', html)
