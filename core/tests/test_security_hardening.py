"""
EduCore – Tests sécurité essentielle (throttle, refresh, headers, Excel, SQLi-like).
"""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import UserSchool
from accounts.tokens import get_tokens_for_user
from core.security import capped_search, sanitize_excel_value
from core.tests.helpers import auth_client, make_school, make_user
from students.models import Classe, Niveau, Student

User = get_user_model()

@override_settings(ALLOWED_HOSTS=['*'])
class AuthThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        # DRF fige THROTTLE_RATES à l'import — patcher la classe pour le test
        from rest_framework.throttling import SimpleRateThrottle
        self._rates = dict(SimpleRateThrottle.THROTTLE_RATES or {})
        SimpleRateThrottle.THROTTLE_RATES = {
            **self._rates,
            'auth': '3/min',
            'anon': '1000/min',
        }
        self.school = make_school('Throttle School', 'throttle-s')
        self.user = make_user('throttle_user', school=self.school, role='admin')
        self.client = APIClient()

    def tearDown(self):
        from rest_framework.throttling import SimpleRateThrottle
        SimpleRateThrottle.THROTTLE_RATES = self._rates
        cache.clear()

    def test_login_throttle_returns_429(self):
        for _ in range(3):
            self.client.post(
                '/api/auth/login/',
                {'username': 'throttle_user', 'password': 'wrong'},
                format='json',
            )
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'throttle_user', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(response.status_code, 429)


@override_settings(
    ALLOWED_HOSTS=['*'],
    LOGIN_LOCKOUT_MAX_ATTEMPTS=3,
    LOGIN_LOCKOUT_WINDOW_SECONDS=900,
)
class LoginLockoutTests(TestCase):
    def setUp(self):
        cache.clear()
        from rest_framework.throttling import SimpleRateThrottle
        self._rates = dict(SimpleRateThrottle.THROTTLE_RATES or {})
        SimpleRateThrottle.THROTTLE_RATES = {
            **self._rates,
            'auth': '1000/min',
            'anon': '1000/min',
        }
        self.school = make_school('Lockout School', 'lockout-s')
        self.user = make_user(
            'lockout_user', school=self.school, role='admin', password='CorrectPass1!',
        )
        self.client = APIClient()

    def tearDown(self):
        from rest_framework.throttling import SimpleRateThrottle
        SimpleRateThrottle.THROTTLE_RATES = self._rates
        cache.clear()

    def test_lockout_after_max_failures(self):
        for _ in range(3):
            r = self.client.post(
                '/api/auth/login/',
                {'username': 'lockout_user', 'password': 'wrong'},
                format='json',
            )
            self.assertIn(r.status_code, (400, 401, 403))
        locked = self.client.post(
            '/api/auth/login/',
            {'username': 'lockout_user', 'password': 'CorrectPass1!'},
            format='json',
        )
        self.assertEqual(locked.status_code, 429)
        self.assertEqual(locked.data.get('code'), 'login_locked')
        self.assertIn('Retry-After', locked)

    def test_success_clears_failures(self):
        self.client.post(
            '/api/auth/login/',
            {'username': 'lockout_user', 'password': 'wrong'},
            format='json',
        )
        ok = self.client.post(
            '/api/auth/login/',
            {'username': 'lockout_user', 'password': 'CorrectPass1!'},
            format='json',
        )
        self.assertEqual(ok.status_code, 200)
        # Failures cleared — can fail again without immediate lockout
        fail = self.client.post(
            '/api/auth/login/',
            {'username': 'lockout_user', 'password': 'wrong'},
            format='json',
        )
        self.assertNotEqual(fail.status_code, 429)


@override_settings(ALLOWED_HOSTS=['*'])
class RefreshMembershipTests(TestCase):
    def setUp(self):
        self.school = make_school('Refresh School', 'refresh-s')
        self.user = make_user('refresh_user', school=self.school, role='admin')
        self.client = APIClient()

    def test_refresh_revoked_membership_returns_401(self):
        tokens = get_tokens_for_user(
            self.user, school=self.school, role='admin', remember_me=False,
        )
        UserSchool.objects.filter(
            user=self.user, school=self.school, role='admin',
        ).update(is_active=False)

        response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data.get('code'), 'token_not_valid')

    def test_refresh_inactive_school_returns_401(self):
        tokens = get_tokens_for_user(
            self.user, school=self.school, role='admin', remember_me=False,
        )
        self.school.is_active = False
        self.school.save(update_fields=['is_active'])

        response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(response.status_code, 401)

    def test_refresh_valid_membership_ok(self):
        tokens = get_tokens_for_user(
            self.user, school=self.school, role='admin', remember_me=False,
        )
        response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_refresh_without_tenant_claims_ok(self):
        tokens = get_tokens_for_user(self.user, remember_me=False)
        response = self.client.post(
            '/api/auth/refresh/',
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(response.status_code, 200)


@override_settings(ALLOWED_HOSTS=['*'], DEBUG=False, SECURE_SSL_REDIRECT=False)
class SecurityHeadersSettingsTests(TestCase):
    def test_prod_security_settings_present(self):
        from django.conf import settings as dj_settings
        self.assertTrue(dj_settings.SECURE_CONTENT_TYPE_NOSNIFF)
        self.assertEqual(dj_settings.X_FRAME_OPTIONS, 'DENY')
        self.assertEqual(dj_settings.SESSION_COOKIE_SAMESITE, 'Lax')
        self.assertEqual(dj_settings.CSRF_COOKIE_SAMESITE, 'Lax')
        self.assertTrue(dj_settings.CONTENT_SECURITY_POLICY)

    def test_api_response_has_csp_header(self):
        client = APIClient()
        response = client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Content-Security-Policy', response)
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')


class ExcelSanitizeTests(TestCase):
    def test_sanitize_formula_prefixes(self):
        self.assertEqual(sanitize_excel_value('=CMD()'), "'=CMD()")
        self.assertEqual(sanitize_excel_value('+1234'), "'+1234")
        self.assertEqual(sanitize_excel_value('-1+1'), "'-1+1")
        self.assertEqual(sanitize_excel_value('@SUM(A1)'), "'@SUM(A1)")
        self.assertEqual(sanitize_excel_value('Dupont'), 'Dupont')
        self.assertEqual(sanitize_excel_value(42), 42)

    def test_capped_search(self):
        long = 'a' * 200
        self.assertEqual(len(capped_search(long, max_len=100)), 100)
        self.assertEqual(capped_search("  x  "), 'x')


@override_settings(ALLOWED_HOSTS=['*'])
class SqlInjectionLikeSearchTests(TestCase):
    def setUp(self):
        self.school = make_school('SQLi School', 'sqli-s')
        self.other = make_school('SQLi Other', 'sqli-o')
        self.admin = make_user('sqli_admin', school=self.school, role='admin')
        niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        classe = Classe.objects.create(school=self.school, nom='6A', niveau=niveau)
        Student.objects.create(
            school=self.school, matricule='SQL-001',
            nom='Safe', prenom='Kid', classe=classe,
        )
        niveau_b = Niveau.objects.create(school=self.other, nom='6ème', ordre=1)
        classe_b = Classe.objects.create(school=self.other, nom='6B', niveau=niveau_b)
        Student.objects.create(
            school=self.other, matricule='SQL-OTHER',
            nom='Other', prenom='Kid', classe=classe_b,
        )
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_sqli_like_search_does_not_leak_other_school(self):
        payload = "' OR 1=1--"
        response = self.client.get('/api/students/', {'search': payload})
        self.assertIn(response.status_code, (200, 403))
        if response.status_code == 200:
            results = response.data.get('results', [])
            ids_or_matricules = [
                (r.get('id'), r.get('matricule')) for r in results
            ]
            self.assertTrue(all(m != 'SQL-OTHER' for _, m in ids_or_matricules))
            for r in results:
                self.assertEqual(r.get('matricule'), 'SQL-001')


@override_settings(ALLOWED_HOSTS=['*'])
class OrderingWhitelistTests(TestCase):
    def setUp(self):
        self.school = make_school('Order School', 'order-s')
        self.admin = make_user('order_admin', school=self.school, role='admin')
        self.client = auth_client(self.admin, school=self.school, role='admin')

    def test_malicious_ordering_does_not_500(self):
        response = self.client.get(
            '/api/hr/personnel/',
            {'ordering': 'password); DROP TABLE students;--'},
        )
        # Whitelist ignore le champ invalide — pas d'erreur serveur
        self.assertIn(response.status_code, (200, 403))
        if response.status_code == 200:
            self.assertNotEqual(response.status_code, 500)


@override_settings(ALLOWED_HOSTS=['*'])
class StudentPhotoPrivateTests(TestCase):
    def setUp(self):
        self.school_a = make_school('Photo A', 'photo-a')
        self.school_b = make_school('Photo B', 'photo-b')
        self.admin_a = make_user('photo_a', school=self.school_a, role='admin')
        self.admin_b = make_user('photo_b', school=self.school_b, role='admin')
        niveau = Niveau.objects.create(school=self.school_a, nom='6ème', ordre=1)
        classe = Classe.objects.create(school=self.school_a, nom='6A', niveau=niveau)
        # Minimal valid PNG
        png = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
            b'\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00'
            b'\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05'
            b'\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        self.student = Student.objects.create(
            school=self.school_a, matricule='PH-001',
            nom='Photo', prenom='Kid', classe=classe,
            photo=SimpleUploadedFile('kid.png', png, content_type='image/png'),
        )

    def test_anonymous_photo_denied(self):
        client = APIClient()
        response = client.get(f'/api/students/{self.student.pk}/photo/')
        self.assertIn(response.status_code, (401, 403))

    def test_other_school_photo_denied(self):
        client = auth_client(self.admin_b, school=self.school_b, role='admin')
        response = client.get(f'/api/students/{self.student.pk}/photo/')
        self.assertIn(response.status_code, (403, 404))

    def test_same_school_photo_ok(self):
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        response = client.get(f'/api/students/{self.student.pk}/photo/')
        self.assertEqual(response.status_code, 200)

    def test_signed_url_allows_anonymous_img(self):
        from core.media import student_photo_api_url
        url = student_photo_api_url(self.student)
        client = APIClient()
        response = client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_signed_url_wrong_sig_denied(self):
        client = APIClient()
        response = client.get(
            f'/api/students/{self.student.pk}/photo/',
            {'exp': '9999999999', 'sig': '0' * 64, 'sid': self.school_a.id},
        )
        self.assertIn(response.status_code, (401, 403))

    def test_direct_media_students_not_served(self):
        """Les chemins students/ ne sont plus exposés en /media/ Django."""
        client = APIClient()
        name = self.student.photo.name
        response = client.get(f'/media/{name}')
        self.assertEqual(response.status_code, 404)

    def test_serializer_photo_is_api_url(self):
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        response = client.get(f'/api/students/{self.student.pk}/')
        self.assertEqual(response.status_code, 200)
        photo = response.data.get('photo') or ''
        self.assertIn(f'/api/students/{self.student.pk}/photo/', photo)
        self.assertIn('sig=', photo)
        self.assertNotIn('/media/students/', photo)


@override_settings(
    ALLOWED_HOSTS=['*'],
    EDUCORE_PRIVATE_KEY_PATH='/tmp/educore_keys/private_key.pem',
    EDUCORE_PUBLIC_KEY_PATH='/tmp/educore_keys/public_key.pem',
)
class PublicVerifyPiiTests(TestCase):
    def setUp(self):
        from finances.tests.keys import ensure_test_rsa_keys
        from finances.models import FeeType
        from finances.services import TransactionService

        ensure_test_rsa_keys('/tmp/educore_keys')
        self.school = make_school('Verify School', 'verify-s')
        self.user = make_user('verify_acc', school=self.school, role='accountant')
        niveau = Niveau.objects.create(school=self.school, nom='6ème', ordre=1)
        classe = Classe.objects.create(school=self.school, nom='6A', niveau=niveau)
        self.student = Student.objects.create(
            school=self.school, matricule='V-001',
            nom='Verify', prenom='Kid', classe=classe,
        )
        fee = FeeType.objects.create(
            school=self.school, name='Scolarité', amount=10000,
        )
        self.tx = TransactionService.create(
            school=self.school, student=self.student, fee_type=fee,
            amount=10000, payment_method='cash', recorded_by=self.user,
        )
        self.client = APIClient()

    def test_public_verify_omits_internal_ids(self):
        response = self.client.get(f'/api/verify/{self.tx.uuid}/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data.get('valid'))
        self.assertNotIn('student_id', response.data)
        self.assertNotIn('transaction_id', response.data)
        self.assertNotIn('hash_input', response.data)
        self.assertIn('student', response.data)
        self.assertIn('receipt_number', response.data)

    def test_public_verify_invalid_uuid_404(self):
        response = self.client.get(
            '/api/verify/00000000-0000-0000-0000-000000000000/',
        )
        self.assertEqual(response.status_code, 404)


@override_settings(ALLOWED_HOSTS=['*'])
class AdvancedFortressSecurityTests(TestCase):
    """
    Tests de sécurité avancée (WAF anti-SQLi/XSS/Traversal, blocage navigation directe API,
    isolation BOLA/BFLA archives, révocation immédiate de rôle rétrogradé, fail-closed serializers).
    """

    def setUp(self):
        cache.clear()
        self.school_a = make_school('Fortress A', 'fortress-a')
        self.school_b = make_school('Fortress B', 'fortress-b')
        self.admin_a = make_user('fort_admin_a', school=self.school_a, role='admin')
        self.student_user_a = make_user('fort_student_a', school=self.school_a, role='student')
        self.niveau_b = Niveau.objects.create(school=self.school_b, nom='6ème', ordre=1)
        self.classe_b = Classe.objects.create(school=self.school_b, nom='6B', niveau=self.niveau_b)

    def tearDown(self):
        cache.clear()

    def test_waf_blocks_sql_union_select_and_xss_and_path_traversal(self):
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        r_sqli = client.get('/api/students/', {'search': '1 UNION ALL SELECT username, password FROM accounts_customuser'})
        self.assertEqual(r_sqli.status_code, 403)
        self.assertEqual(r_sqli.json().get('code'), 'waf_payload_blocked')

        r_xss = client.get('/api/students/', {'search': '<script>alert(document.cookie)</script>'})
        self.assertEqual(r_xss.status_code, 403)
        self.assertEqual(r_xss.json().get('code'), 'waf_payload_blocked')

        r_trav = client.get('/api/students/', {'classe': '../../etc/passwd'})
        self.assertEqual(r_trav.status_code, 403)
        self.assertEqual(r_trav.json().get('code'), 'waf_payload_blocked')

    def test_direct_browser_navigation_to_api_is_blocked(self):
        client = APIClient()
        response = client.get(
            '/api/students/',
            HTTP_SEC_FETCH_MODE='navigate',
            HTTP_SEC_FETCH_DEST='document',
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json().get('code'), 'direct_api_access_denied')

    def test_student_role_cannot_access_staff_archives_bola(self):
        client = auth_client(self.student_user_a, school=self.school_a, role='student')
        r1 = client.get('/api/students/archives/')
        self.assertEqual(r1.status_code, 403)
        r2 = client.get('/api/students/archives/2025-2026/students/1/')
        self.assertEqual(r2.status_code, 403)

    def test_revoked_admin_role_jwt_is_immediately_rejected(self):
        # User has both admin and teacher roles initially; holds an admin JWT
        UserSchool.objects.get_or_create(
            user=self.admin_a, school=self.school_a, role='teacher',
            defaults={'is_active': True},
        )
        client = auth_client(self.admin_a, school=self.school_a, role='admin')
        # Demote user: deactivate admin membership while teacher membership stays active
        UserSchool.objects.filter(
            user=self.admin_a, school=self.school_a, role='admin',
        ).update(is_active=False)

        response = client.get('/api/auth/users/')
        self.assertEqual(response.status_code, 403)

    def test_tenant_scoped_serializer_is_fail_closed_without_school_context(self):
        from students.serializers import StudentDetailSerializer
        ser = StudentDetailSerializer(
            data={'matricule': 'X-01', 'nom': 'Test', 'prenom': 'FailClosed', 'classe': self.classe_b.id},
            context={},  # No request/school context passed
        )
        self.assertFalse(ser.is_valid())
        self.assertIn('classe', ser.errors)
