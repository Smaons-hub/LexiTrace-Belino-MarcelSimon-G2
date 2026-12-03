import shutil
import tempfile

from django.conf import settings
from django.test.runner import DiscoverRunner
from django.test.utils import override_settings


class KeepDatabaseRunner(DiscoverRunner):
    def __init__(self, *args, **kwargs):
        kwargs['keepdb'] = True
        super().__init__(*args, **kwargs)

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self.media_root = tempfile.mkdtemp(prefix='lexitrace_test_media_')
        self.storage_override = override_settings(
            STORAGES={
                **settings.STORAGES,
                'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
            },
            MEDIA_ROOT=self.media_root,
        )
        self.storage_override.enable()

    def teardown_test_environment(self, **kwargs):
        self.storage_override.disable()
        shutil.rmtree(self.media_root, ignore_errors=True)
        super().teardown_test_environment(**kwargs)
