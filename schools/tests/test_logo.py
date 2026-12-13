"""
Tests traitement logo école + upload profil.
"""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from core.tests.helpers import auth_client, make_school, make_user
from schools.logo_processing import (
    LogoProcessingError,
    process_school_logo,
)


def _make_jpeg_bytes(color=(30, 90, 200), bg=(255, 255, 255), size=(120, 120)):
    """Carré coloré centré sur fond blanc → JPEG."""
    img = Image.new('RGB', size, bg)
    for x in range(30, 90):
        for y in range(30, 90):
            img.putpixel((x, y), color)
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    return buf.getvalue()


def _make_webp_bytes():
    img = Image.new('RGB', (80, 80), (255, 255, 255))
    for x in range(20, 60):
        for y in range(20, 60):
            img.putpixel((x, y), (200, 40, 40))
    buf = io.BytesIO()
    img.save(buf, format='WEBP')
    return buf.getvalue()


class LogoProcessingUnitTests(TestCase):
    def test_jpeg_converted_to_png_with_alpha(self):
        raw = _make_jpeg_bytes()
        result = process_school_logo(raw, filename='ecole.jpg')
        self.assertTrue(result.name.endswith('.png'))
        out = Image.open(io.BytesIO(result.read()))
        self.assertEqual(out.format, 'PNG')
        self.assertEqual(out.mode, 'RGBA')
        # Fond blanc du JPEG doit devenir transparent (alpha bas aux coins)
        corner_alpha = out.getpixel((2, 2))[3]
        self.assertLess(corner_alpha, 40)

    def test_webp_accepted(self):
        raw = _make_webp_bytes()
        result = process_school_logo(raw, filename='logo.webp')
        out = Image.open(io.BytesIO(result.read()))
        self.assertEqual(out.mode, 'RGBA')

    def test_rejects_bad_extension(self):
        with self.assertRaises(LogoProcessingError):
            process_school_logo(b'not-an-image', filename='virus.exe')

    def test_rejects_unreadable_payload(self):
        with self.assertRaises(LogoProcessingError):
            process_school_logo(b'%%%not-image%%%', filename='bad.png')


@override_settings(ALLOWED_HOSTS=['*'])
class SchoolLogoUploadApiTests(TestCase):
    def setUp(self):
        self.school = make_school('Logo School', 'logo-school')
        self.admin = make_user('logo_admin', school=self.school, role='admin')
        self.teacher = make_user('logo_teacher', school=self.school, role='teacher')

    def test_admin_can_upload_logo(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        upload = SimpleUploadedFile(
            'brand.jpg',
            _make_jpeg_bytes(),
            content_type='image/jpeg',
        )
        response = client.patch(
            '/api/schools/profile/',
            {'logo': upload},
            format='multipart',
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.school.refresh_from_db()
        self.assertTrue(bool(self.school.logo))
        self.assertTrue(self.school.logo.name.endswith('.png'))
        self.assertTrue(response.data.get('logo_url'))

        # Fichier stocké = PNG
        with self.school.logo.open('rb') as fh:
            stored = Image.open(fh)
            self.assertEqual(stored.format, 'PNG')
            self.assertEqual(stored.mode, 'RGBA')

    def test_teacher_cannot_upload_logo(self):
        client = auth_client(self.teacher, school=self.school, role='teacher')
        upload = SimpleUploadedFile(
            'brand.jpg',
            _make_jpeg_bytes(),
            content_type='image/jpeg',
        )
        response = client.patch(
            '/api/schools/profile/',
            {'logo': upload},
            format='multipart',
        )
        self.assertEqual(response.status_code, 403)

    def test_endpoint_never_leaks_500_on_unreadable_logo(self):
        """Fichier illisible via l'API : 400 avec message clair, jamais un 500."""
        client = auth_client(self.admin, school=self.school, role='admin')
        upload = SimpleUploadedFile(
            'corrupt.png',
            b'%%%not-an-image-at-all%%%',
            content_type='image/png',
        )
        response = client.patch(
            '/api/schools/profile/',
            {'logo': upload},
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('logo', response.data)
        self.assertTrue(str(response.data['logo'][0]))

        # L'école n'a pas de logo enregistré
        self.school.refresh_from_db()
        self.assertFalse(bool(self.school.logo))

    def test_endpoint_rejects_svg_with_clear_message(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        upload = SimpleUploadedFile(
            'logo.svg',
            b'<svg xmlns="http://www.w3.org/2000/svg"></svg>',
            content_type='image/svg+xml',
        )
        response = client.patch(
            '/api/schools/profile/',
            {'logo': upload},
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('svg', str(response.data['logo'][0]).lower())

    def test_admin_can_clear_logo(self):
        client = auth_client(self.admin, school=self.school, role='admin')
        upload = SimpleUploadedFile(
            'brand.webp',
            _make_webp_bytes(),
            content_type='image/webp',
        )
        client.patch('/api/schools/profile/', {'logo': upload}, format='multipart')
        self.school.refresh_from_db()
        self.assertTrue(bool(self.school.logo))

        response = client.patch(
            '/api/schools/profile/',
            {'clear_logo': True},
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.school.refresh_from_db()
        self.assertFalse(bool(self.school.logo))
        self.assertIsNone(response.data.get('logo_url'))
