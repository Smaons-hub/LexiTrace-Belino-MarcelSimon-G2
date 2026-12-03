import re
import uuid
from pathlib import PurePath

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Length, Lower
from django.db.models.lookups import GreaterThanOrEqual

CONTACT_PATTERN = re.compile(r'^[0-9+\-()\s]+$')
CONTACT_MIN_DIGITS = 7
CONTACT_MAX_DIGITS = 15
SEARCH_MIN_LENGTH = 2
SEARCH_UNIQUE_CONSTRAINT = 'accounts_search_unique_query_per_user'


def validate_contact_number(value):
    number = (value or '').strip()
    if not number:
        return
    if not CONTACT_PATTERN.match(number):
        raise ValidationError('Use only digits, spaces, +, - and parentheses.', code='invalid_characters')
    digits = sum(char.isdigit() for char in number)
    if not CONTACT_MIN_DIGITS <= digits <= CONTACT_MAX_DIGITS:
        raise ValidationError('Enter a contact number with 7 to 15 digits.', code='invalid_length')


def profile_photo_upload_to(instance, filename):
    return f'profile_photos/{uuid.uuid4().hex}{PurePath(filename).suffix.lower()}'


class Role(models.TextChoices):
    LEARNER = 'learner', 'Learner'
    ADMIN = 'admin', 'Admin'


class LanguageLevel(models.TextChoices):
    BEGINNER = 'beginner', 'Beginner'
    INTERMEDIATE = 'intermediate', 'Intermediate'
    ADVANCED = 'advanced', 'Advanced'


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', User.Role.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    Role = Role
    LanguageLevel = LanguageLevel

    email = models.EmailField('email address', unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.LEARNER)
    contact_number = models.CharField(max_length=20, blank=True, validators=[validate_contact_number])
    profile_photo = models.ImageField(upload_to=profile_photo_upload_to, blank=True, null=True)
    language_level = models.CharField(
        max_length=20,
        choices=LanguageLevel.choices,
        default=LanguageLevel.INTERMEDIATE,
    )
    offline_download = models.BooleanField(
        'Download offline dictionary data',
        default=True,
    )

    objects = CustomUserManager()

    class Meta(AbstractUser.Meta):
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name='accounts_user_role_valid',
                violation_error_message='Select a valid role.',
            ),
            models.CheckConstraint(
                condition=models.Q(language_level__in=LanguageLevel.values),
                name='accounts_user_language_level_valid',
                violation_error_message='Select a valid language level.',
            ),
            models.UniqueConstraint(
                Lower('username'),
                name='accounts_user_username_ci_unique',
                violation_error_message='This username is already taken.',
            ),
            models.UniqueConstraint(
                Lower('email'),
                name='accounts_user_email_ci_unique',
                violation_error_message='An account with this email already exists.',
            ),
        ]

    def __str__(self):
        return self.username

    @property
    def display_name(self):
        return self.get_full_name() or self.username


class SearchHistory(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='search_history',
    )
    query = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at', '-pk')
        verbose_name = 'search history entry'
        verbose_name_plural = 'search history'
        constraints = [
            models.UniqueConstraint(
                'user',
                Lower('query'),
                name=SEARCH_UNIQUE_CONSTRAINT,
                violation_error_message='This search is already in your history.',
            ),
            models.CheckConstraint(
                condition=GreaterThanOrEqual(Length('query'), SEARCH_MIN_LENGTH),
                name='accounts_search_query_min_length',
                violation_error_message='Your search must be at least 2 characters long.',
            ),
        ]

    def __str__(self):
        return self.query
