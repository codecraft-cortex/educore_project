"""
EduCore – Tests P4 : SECRET_KEY fail-fast + Redis obligatoire en production.
"""
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from core.security import (
    INSECURE_SECRET_KEYS,
    ensure_prod_cache,
    ensure_secure_secret_key,
    is_insecure_secret_key,
)


class SecretKeyProductionGuardTests(SimpleTestCase):
    def test_insecure_keys_are_detected(self):
        for key in INSECURE_SECRET_KEYS | {'django-insecure-generated-placeholder'}:
            with self.subTest(key=key or '(empty)'):
                self.assertTrue(is_insecure_secret_key(key))

    def test_strong_secret_is_accepted(self):
        self.assertFalse(
            is_insecure_secret_key('x' * 50 + '-strong-unique-secret')
        )

    def test_insecure_secret_rejected_when_debug_false(self):
        for key in INSECURE_SECRET_KEYS | {'django-insecure-generated-placeholder'}:
            with self.subTest(key=key or '(empty)'):
                with self.assertRaises(ImproperlyConfigured) as ctx:
                    ensure_secure_secret_key(key, debug=False, running_tests=False)
                self.assertIn('SECRET_KEY', str(ctx.exception))

    def test_insecure_secret_allowed_when_debug_true(self):
        ensure_secure_secret_key('changeme-in-production', debug=True, running_tests=False)

    def test_insecure_secret_allowed_during_tests(self):
        ensure_secure_secret_key('changeme-in-production', debug=False, running_tests=True)


class ProdCacheGuardTests(SimpleTestCase):
    def test_missing_redis_rejected_when_debug_false(self):
        with self.assertRaises(ImproperlyConfigured) as ctx:
            ensure_prod_cache(debug=False, running_tests=False, cache_url='')
        self.assertIn('REDIS', str(ctx.exception).upper())

    def test_redis_url_accepted(self):
        ensure_prod_cache(
            debug=False, running_tests=False, cache_url='redis://127.0.0.1:6379/1',
        )

    def test_missing_redis_allowed_in_debug(self):
        ensure_prod_cache(debug=True, running_tests=False, cache_url='')

    def test_missing_redis_allowed_during_tests(self):
        ensure_prod_cache(debug=False, running_tests=True, cache_url='')
