from datetime import timedelta
from unittest import mock

from django.db.models.query import QuerySet
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import SearchHistory, User
from accounts.views import SEARCH_HISTORY_LIMIT

PASSWORD = 'Lexi-Trace-Test-2026!'
SUBMIT_URL = reverse('accounts:search_submit')
CLEAR_URL = reverse('accounts:search_clear')
DASHBOARD_URL = reverse('accounts:learner_dashboard')
LOGIN_URL = reverse('accounts:login')


def delete_url(search):
    return reverse('accounts:search_delete', args=[search.pk])


class SearchHistoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user('lena', 'lena@example.com', PASSWORD)
        cls.other = User.objects.create_user('omar', 'omar@example.com', PASSWORD)

    def setUp(self):
        self.client.force_login(self.learner)

    def history(self, user=None):
        return SearchHistory.objects.filter(user=user or self.learner)

    def submit(self, query):
        return self.client.post(SUBMIT_URL, {'query': query}, follow=True)

    def test_valid_search_is_saved_and_redirects_to_the_dashboard(self):
        response = self.submit('  bank  ')
        self.assertRedirects(response, DASHBOARD_URL)
        self.assertEqual(list(self.history().values_list('query', flat=True)), ['bank'])
        self.assertContains(response, 'Search for &quot;bank&quot; saved.')

    def test_too_short_search_is_rejected_with_a_message(self):
        response = self.submit('a')
        self.assertFalse(self.history().exists())
        self.assertContains(response, 'Your search must be at least 2 characters long.')

    def test_too_long_search_is_rejected_with_a_message(self):
        response = self.submit('a' * 201)
        self.assertFalse(self.history().exists())
        self.assertContains(response, 'Your search must be 200 characters or fewer.')

    def test_duplicate_search_ignoring_case_updates_instead_of_adding(self):
        existing = SearchHistory.objects.create(user=self.learner, query='Bank')
        SearchHistory.objects.filter(pk=existing.pk).update(created_at=timezone.now() - timedelta(days=1))
        self.submit('bANK')
        self.assertEqual(self.history().count(), 1)
        existing.refresh_from_db()
        self.assertGreater(existing.created_at, timezone.now() - timedelta(minutes=1))

    def test_duplicate_search_race_falls_back_to_updating_the_existing_row(self):
        SearchHistory.objects.create(user=self.learner, query='bank')
        real_first = QuerySet.first
        hidden = []

        def first_hiding_the_existing_row(queryset):
            if queryset.model is SearchHistory and not hidden:
                hidden.append(True)
                return None
            return real_first(queryset)

        with mock.patch.object(QuerySet, 'first', first_hiding_the_existing_row):
            response = self.submit('Bank')
        self.assertEqual(hidden, [True])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.history().count(), 1)
        self.assertContains(response, 'Search for &quot;Bank&quot; saved.')

    def test_only_the_newest_twenty_searches_are_kept(self):
        searches = [
            SearchHistory.objects.create(user=self.learner, query=f'word {number}')
            for number in range(SEARCH_HISTORY_LIMIT)
        ]
        self.submit('newest')
        self.assertEqual(self.history().count(), SEARCH_HISTORY_LIMIT)
        self.assertFalse(self.history().filter(pk=searches[0].pk).exists())
        self.assertTrue(self.history().filter(query='newest').exists())

    def test_get_on_delete_shows_a_confirmation_and_changes_nothing(self):
        search = SearchHistory.objects.create(user=self.learner, query='bank')
        response = self.client.get(delete_url(search))
        self.assertTemplateUsed(response, 'accounts/search_confirm_delete.html')
        self.assertContains(response, 'Remove this search?')
        self.assertTrue(self.history().filter(pk=search.pk).exists())

    def test_get_on_clear_shows_a_confirmation_and_changes_nothing(self):
        SearchHistory.objects.create(user=self.learner, query='bank')
        SearchHistory.objects.create(user=self.learner, query='river')
        response = self.client.get(CLEAR_URL)
        self.assertTemplateUsed(response, 'accounts/search_confirm_clear.html')
        self.assertContains(response, 'You are about to remove 2 searches from your history.')
        self.assertEqual(self.history().count(), 2)

    def test_post_on_delete_removes_the_search(self):
        search = SearchHistory.objects.create(user=self.learner, query='bank')
        response = self.client.post(delete_url(search), follow=True)
        self.assertRedirects(response, DASHBOARD_URL)
        self.assertFalse(self.history().exists())
        self.assertContains(response, 'Removed &quot;bank&quot; from your recent searches.')

    def test_post_on_clear_removes_only_your_own_searches(self):
        SearchHistory.objects.create(user=self.learner, query='bank')
        SearchHistory.objects.create(user=self.other, query='bank')
        response = self.client.post(CLEAR_URL, follow=True)
        self.assertFalse(self.history().exists())
        self.assertTrue(self.history(self.other).exists())
        self.assertContains(response, 'Your recent searches have been cleared.')

    def test_another_users_search_id_gives_404(self):
        search = SearchHistory.objects.create(user=self.other, query='bank')
        self.assertEqual(self.client.get(delete_url(search)).status_code, 404)
        self.assertEqual(self.client.post(delete_url(search)).status_code, 404)
        self.assertTrue(SearchHistory.objects.filter(pk=search.pk).exists())

    def test_search_urls_require_login(self):
        search = SearchHistory.objects.create(user=self.learner, query='bank')
        self.client.logout()
        for method, url in (('post', SUBMIT_URL), ('get', delete_url(search)), ('post', delete_url(search)),
                            ('get', CLEAR_URL), ('post', CLEAR_URL)):
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response['Location'].startswith(f'{LOGIN_URL}?next='))
        self.assertTrue(SearchHistory.objects.filter(pk=search.pk).exists())

    def test_dashboard_links_to_the_confirmation_pages(self):
        search = SearchHistory.objects.create(user=self.learner, query='bank')
        response = self.client.get(DASHBOARD_URL)
        self.assertContains(response, f'href="{delete_url(search)}"')
        self.assertContains(response, f'href="{CLEAR_URL}"')
