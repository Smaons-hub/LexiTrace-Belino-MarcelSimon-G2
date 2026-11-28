from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from vault.models import VaultEntry

PASSWORD = 'Lexi-Trace-Test-2026!'


class HttpMethodTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user('lena', 'lena@example.com', PASSWORD)
        cls.entry = VaultEntry.objects.create(user=cls.learner, word='harbor', meaning='A safe place for ships.')

    def setUp(self):
        self.client.force_login(self.learner)
        self.form_views = [reverse('vault:create'), reverse('vault:update', args=[self.entry.pk]), reverse('accounts:profile_edit')]
        self.confirmation_views = [reverse('vault:delete', args=[self.entry.pk]), reverse('accounts:search_clear')]
        self.read_only_views = [
            reverse('vault:list'),
            reverse('vault:detail', args=[self.entry.pk]),
            reverse('accounts:learner_dashboard'),
            reverse('accounts:profile'),
        ]

    def test_put_and_delete_give_405_on_form_confirmation_and_read_only_views(self):
        for url in self.form_views + self.confirmation_views + self.read_only_views:
            with self.subTest(url=url):
                self.assertEqual(self.client.generic('PUT', url).status_code, 405)
                self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertTrue(VaultEntry.objects.filter(pk=self.entry.pk).exists())

    def test_head_gives_200_on_read_only_views(self):
        for url in self.read_only_views:
            with self.subTest(url=url):
                response = self.client.head(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, b'')

    def test_head_gives_405_on_form_and_confirmation_views(self):
        for url in self.form_views + self.confirmation_views:
            with self.subTest(url=url):
                self.assertEqual(self.client.head(url).status_code, 405)

    def test_login_page_allows_get_post_and_head_only(self):
        self.client.logout()
        url = reverse('accounts:login')
        self.assertEqual(self.client.head(url).status_code, 200)
        self.assertEqual(self.client.generic('PUT', url).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_logged_in_user_on_register_or_login_is_redirected_with_an_info_message(self):
        for name in ('accounts:register', 'accounts:login'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name), follow=True)
                self.assertRedirects(response, reverse('accounts:learner_dashboard'), fetch_redirect_response=False)
                self.assertContains(response, 'data-message-level="info"')
                self.assertContains(response, 'You are already logged in.')
