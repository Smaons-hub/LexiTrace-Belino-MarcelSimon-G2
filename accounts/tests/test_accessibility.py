import re

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from vault.models import VaultEntry, VaultTag

PASSWORD = 'Lexi-Trace-Test-2026!'
STATUS_REGION = '<div class="visually-hidden" id="live-status" role="status" aria-live="polite" aria-atomic="true"></div>'
ALERT_REGION = '<div class="visually-hidden" id="live-alert" role="alert" aria-live="assertive" aria-atomic="true"></div>'


class AccessibilityMarkupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user('lena', 'lena@example.com', PASSWORD)
        cls.admin = User.objects.create_user('ada', 'ada@example.com', PASSWORD, role=User.Role.ADMIN)
        cls.travel = VaultTag.objects.create(user=cls.learner, name='Travel')
        cls.entry = VaultEntry.objects.create(user=cls.learner, word='harbor', meaning='A safe place.', is_favorite=True)
        cls.entry.set_tags([cls.travel])

    def assert_live_regions(self, response):
        self.assertContains(response, STATUS_REGION, count=1)
        self.assertContains(response, ALERT_REGION, count=1)
        self.assertContains(response, '<script src="/static/js/messages.js"></script>')

    def test_live_regions_are_always_rendered_empty_on_a_page_without_messages(self):
        response = self.client.get(reverse('accounts:home'))
        self.assert_live_regions(response)
        self.assertNotContains(response, 'data-message-level')

    def test_live_regions_are_rendered_empty_and_alerts_are_not_live_on_a_page_with_a_message(self):
        response = self.client.post(
            reverse('accounts:login'), {'username': 'lena', 'password': PASSWORD}, follow=True
        )
        self.assert_live_regions(response)
        alerts = re.findall(r'<div class="alert [^>]*>', response.content.decode())
        self.assertEqual(len(alerts), 1)
        self.assertIn('data-message-level="success"', alerts[0])
        self.assertNotIn('aria-live', alerts[0])
        self.assertNotIn('role=', alerts[0])

    def test_favorites_toggle_uses_aria_pressed_and_the_all_chip_keeps_aria_current(self):
        self.client.force_login(self.learner)
        for fav, pressed in (('1', 'true'), ('', 'false')):
            with self.subTest(fav=fav):
                body = self.client.get(reverse('vault:list'), {'fav': fav}).content.decode()
                toggle = re.search(r'<button [^>]*id="vault-fav-toggle"[^>]*>', body).group(0)
                self.assertIn(f'aria-pressed="{pressed}"', toggle)
                self.assertNotIn('aria-current', toggle)
                self.assertRegex(body, r'<a class="tag-chip" href="[^"]*" aria-current="true">All ')
                self.assertIn('<span class="vault-filter-label" id="vault-tag-filter-label">Tags</span>', body)

    def test_stacked_tables_keep_table_roles_and_hide_mobile_labels_from_screen_readers(self):
        self.client.force_login(self.admin)
        for url in (reverse('accounts:admin_dashboard'), reverse('vault:admin_entry_list')):
            with self.subTest(url=url):
                body = self.client.get(url).content.decode()
                self.assertIn('<table class="table table-stack align-middle mb-0" role="table">', body)
                self.assertIn('<thead role="rowgroup">', body)
                self.assertIn('<tbody role="rowgroup">', body)
                self.assertIn('role="columnheader"', body)
                self.assertIn('role="cell"', body)
                labels = re.findall(r'<span class="table-stack-label"[^>]*>', body)
                self.assertTrue(labels)
                self.assertTrue(all('aria-hidden="true"' in label for label in labels))
                self.assertNotIn('data-label', body)
