from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import SearchHistory, User

PASSWORD = 'Lexi-Trace-Test-2026!'


class AccountIntegrityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user('lena', 'lena@example.com', PASSWORD)

    def assert_rejected_by(self, constraint_name, create):
        with self.assertRaisesMessage(IntegrityError, constraint_name):
            with transaction.atomic():
                create()

    def test_database_rejects_a_role_outside_the_choices(self):
        self.assert_rejected_by(
            'accounts_user_role_valid',
            lambda: User.objects.create(username='boss', email='boss@example.com', role='boss'),
        )

    def test_database_rejects_a_language_level_outside_the_choices(self):
        self.assert_rejected_by(
            'accounts_user_language_level_valid',
            lambda: User.objects.create(username='expert', email='expert@example.com', language_level='expert'),
        )

    def test_database_rejects_a_username_that_differs_only_in_case(self):
        User.objects.create(username='Bob', email='bob1@example.com')
        self.assert_rejected_by(
            'accounts_user_username_ci_unique',
            lambda: User.objects.create(username='bob', email='bob2@example.com'),
        )

    def test_database_rejects_an_email_that_differs_only_in_case(self):
        self.assert_rejected_by(
            'accounts_user_email_ci_unique',
            lambda: User.objects.create(username='lena2', email='LENA@Example.com'),
        )

    def test_database_rejects_a_duplicate_search_ignoring_case(self):
        SearchHistory.objects.create(user=self.learner, query='Bank')
        self.assert_rejected_by(
            'accounts_search_unique_query_per_user',
            lambda: SearchHistory.objects.create(user=self.learner, query='bank'),
        )

    def test_same_search_is_allowed_for_another_user(self):
        other = User.objects.create_user('omar', 'omar@example.com', PASSWORD)
        SearchHistory.objects.create(user=self.learner, query='bank')
        SearchHistory.objects.create(user=other, query='bank')
        self.assertEqual(SearchHistory.objects.filter(query='bank').count(), 2)

    def test_database_rejects_a_search_shorter_than_two_characters(self):
        self.assert_rejected_by(
            'accounts_search_query_min_length',
            lambda: SearchHistory.objects.create(user=self.learner, query='a'),
        )

    def test_contact_number_validator_runs_on_the_model(self):
        for number, message in (
            ('call me', 'Use only digits, spaces, +, - and parentheses.'),
            ('12345', 'Enter a contact number with 7 to 15 digits.'),
        ):
            with self.subTest(number=number):
                self.learner.contact_number = number
                with self.assertRaises(ValidationError) as caught:
                    self.learner.full_clean()
                self.assertEqual(caught.exception.message_dict['contact_number'], [message])
        self.learner.contact_number = '+63 917 123 4567'
        self.learner.full_clean()
