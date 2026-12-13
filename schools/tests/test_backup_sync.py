"""
Tests du sync de sauvegarde chiffrée externe (S3 / HTTP).
"""
import json
import zipfile
from datetime import timedelta
from io import BytesIO

from django.test import TestCase, override_settings
from django.utils import timezone

from schools.backup_sync import build_backup_bytes, sync_school_backup
from schools.models import BackupSyncLog, School, Subscription


class BuildBackupTests(TestCase):

    def setUp(self):
        self.school = School.objects.create(
            name='École Sync', subdomain='sync', city='Douala', country='Cameroun',
        )
        Subscription.objects.create(
            school=self.school, plan='classic', duration_months=1,
            end_date=timezone.now() + timedelta(days=30),
        )

    def test_backup_bytes_is_encrypted_zip(self):
        data, filename = build_backup_bytes(self.school)
        self.assertTrue(filename.startswith(f'backup_{self.school.id}_'))
        self.assertTrue(filename.endswith('.zip.enc'))
        with zipfile.ZipFile(BytesIO(data)) as zf:
            self.assertIn('payload.enc', zf.namelist())
            meta = json.loads(zf.read('meta.json'))
            self.assertEqual(meta['school_id'], self.school.id)
            self.assertEqual(meta['dest'], 'external_sync')
            self.assertEqual(len(meta['sha256']), 64)
        # Le payload est bien du Fernet (commence par le token b'gAAAA')
        with zipfile.ZipFile(BytesIO(data)) as zf:
            payload = zf.read('payload.enc')
        from cryptography.fernet import Fernet, InvalidToken
        self.assertTrue(payload.startswith(b'gAAAA'))

    def test_sync_logs_result(self):
        """Sans destination configurée : échec journalisé, jamais de crash."""
        with override_settings():
            result = sync_school_backup(self.school)
        self.assertFalse(result['ok'])
        log = BackupSyncLog.objects.filter(school=self.school).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.status, 'error')
        self.assertIn('non défini', log.detail)
