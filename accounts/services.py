from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from vault.models import VaultEntry, VaultTag

from .models import User

RECENT_WORDS_SHOWN = 3
REMOVAL_NOTICES_SHOWN = 5
TOP_LEARNERS_SHOWN = 5
LANGUAGE_LEVELS = (
    (0, 'Beginner'),
    (25, 'Intermediate'),
    (100, 'Advanced'),
)


def get_daily_review(user):
    entries = user.vault_entries.order_by('pk')
    count = entries.count()
    if not count:
        return None
    index = (timezone.localdate().toordinal() + user.pk) % count
    return entries[index]


def get_removal_notices(user):
    notices = user.removal_notices.filter(dismissed_at__isnull=True)
    total = notices.count()
    shown = list(notices[:REMOVAL_NOTICES_SHOWN]) if total else []
    return {'shown': shown, 'more': total - len(shown)}


def get_vault_counts(user):
    counts = user.vault_entries.aggregate(
        words=Count('pk'),
        favorites=Count('pk', filter=Q(is_favorite=True)),
    )
    return {
        'words': counts['words'],
        'favorites': counts['favorites'],
        'tags': user.vault_tags.count(),
    }


def get_language_progress(user, word_count=None):
    if user.role != User.Role.LEARNER:
        return None
    if word_count is None:
        word_count = user.vault_entries.count()
    index = max(i for i, (minimum, _) in enumerate(LANGUAGE_LEVELS) if word_count >= minimum)
    progress = {
        'level': LANGUAGE_LEVELS[index][1],
        'count': word_count,
        'next_level': None,
        'needed': 0,
        'goal': LANGUAGE_LEVELS[-1][0],
        'percent': 100,
    }
    if index + 1 < len(LANGUAGE_LEVELS):
        goal, next_level = LANGUAGE_LEVELS[index + 1]
        progress.update(
            next_level=next_level,
            needed=goal - word_count,
            goal=goal,
            percent=word_count * 100 // goal,
        )
    return progress


def get_vault_summary(user):
    summary = get_vault_counts(user)
    summary['recent'] = []
    if summary['words']:
        summary['recent'] = list(user.vault_entries.order_by('-created_at', '-pk')[:RECENT_WORDS_SHOWN])
    return summary


def get_vault_overview():
    week_ago = timezone.now() - timedelta(days=7)
    totals = VaultEntry.objects.aggregate(
        words=Count('pk'),
        words_this_week=Count('pk', filter=Q(created_at__gte=week_ago)),
    )
    top_learners = (
        User.objects
        .filter(role=User.Role.LEARNER)
        .annotate(word_count=Count('vault_entries'))
        .filter(word_count__gt=0)
        .only('username')
        .order_by('-word_count', 'username')[:TOP_LEARNERS_SHOWN]
    )
    return {
        'words': totals['words'],
        'words_this_week': totals['words_this_week'],
        'tags': VaultTag.objects.count(),
        'top_learners': list(top_learners),
    }
