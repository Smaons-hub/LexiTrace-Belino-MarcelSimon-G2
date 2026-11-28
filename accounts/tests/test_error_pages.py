from django.test import Client, TestCase, override_settings
from django.urls import include, path, reverse


def raise_error(request):
    raise RuntimeError('Forced test error')


urlpatterns = [
    path('test-only/server-error/', raise_error),
    path('', include('config.urls')),
]


@override_settings(DEBUG=False)
class ErrorPageTests(TestCase):
    def test_unknown_url_uses_the_custom_404_page(self):
        response = self.client.get('/this-page-does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'We couldn&rsquo;t find that page', status_code=404)

    @override_settings(ROOT_URLCONF='accounts.tests.test_error_pages')
    def test_server_error_uses_the_self_contained_500_page(self):
        client = Client(raise_request_exception=False)
        with self.assertLogs('django.request', level='ERROR'):
            response = client.get('/test-only/server-error/')
        self.assertEqual(response.status_code, 500)
        self.assertTemplateUsed(response, '500.html')
        self.assertTemplateNotUsed(response, 'base.html')
        self.assertContains(response, 'Something went wrong on our side', status_code=500)
        self.assertNotContains(response, 'Traceback', status_code=500)

    def test_disallowed_host_uses_the_custom_400_page(self):
        with self.assertLogs('django.security.DisallowedHost', level='ERROR'):
            response = self.client.get(reverse('accounts:home'), HTTP_HOST='not-allowed.example')
        self.assertEqual(response.status_code, 400)
        self.assertTemplateUsed(response, '400.html')
        self.assertContains(response, 'We couldn&rsquo;t read that request', status_code=400)

    def test_post_without_csrf_token_uses_the_custom_csrf_page(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('accounts:login'), {'username': 'nobody', 'password': 'wrong'})
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, '403_csrf.html')
        self.assertContains(response, 'This form has expired', status_code=403)
