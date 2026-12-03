from django.test import TestCase
from django.urls import reverse

from accounts.forms import ProfileForm
from accounts.models import User
from accounts.services import get_language_progress

PASSWORD = 'Lexi-Trace-Test-2026!'


class LanguageLevelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user(
            'lara', 'lara@example.com', PASSWORD, first_name='Lara', last_name='Level'
        )
        cls.admin = User.objects.create_superuser(
            'adam', 'adam@example.com', PASSWORD, first_name='Adam', last_name='Admin'
        )

    def test_level_boundaries(self):
        cases = {
            0: ('Beginner', 'Intermediate', 25),
            24: ('Beginner', 'Intermediate', 1),
            25: ('Intermediate', 'Advanced', 75),
            99: ('Intermediate', 'Advanced', 1),
            100: ('Advanced', None, 0),
            150: ('Advanced', None, 0),
        }
        for count, expected in cases.items():
            with self.subTest(count=count):
                progress = get_language_progress(self.learner, count)
                self.assertEqual((progress['level'], progress['next_level'], progress['needed']), expected)
                self.assertEqual(progress['count'], count)

    def test_level_counts_the_vault_when_no_count_is_given(self):
        self.learner.vault_entries.create(word='lexicon', meaning='A list of words.')
        progress = get_language_progress(self.learner)
        self.assertEqual((progress['level'], progress['count'], progress['needed']), ('Beginner', 1, 24))

    def test_admins_have_no_level(self):
        self.assertIsNone(get_language_progress(self.admin))

    def test_language_level_is_gone_from_the_edit_form(self):
        self.assertNotIn('language_level', ProfileForm(instance=self.learner).fields)
        self.client.force_login(self.learner)
        response = self.client.get(reverse('accounts:profile_edit'))
        self.assertNotContains(response, 'language_level')

    def test_profile_shows_the_level_with_a_progress_bar(self):
        self.client.force_login(self.learner)
        response = self.client.get(reverse('accounts:profile'))
        self.assertContains(response, 'role="progressbar"')
        self.assertContains(response, 'aria-valuetext="0 of 25 words, 25 more to Intermediate"')
        self.assertContains(response, '0 / 25 words &middot; 25 more to Intermediate')
