"""
EduCore – Tests de la commande de génération des clés RSA.
"""
import os
import tempfile
import shutil
from io import StringIO

from django.test import TestCase, override_settings
from django.core.management import call_command
from cryptography.hazmat.primitives import serialization


class GenerateRsaKeysCommandTests(TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.private_path = os.path.join(self.tmp, 'keys', 'private_key.pem')
        self.public_path = os.path.join(self.tmp, 'keys', 'public_key.pem')
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _run(self, *args):
        out = StringIO()
        with override_settings(
            EDUCORE_PRIVATE_KEY_PATH=self.private_path,
            EDUCORE_PUBLIC_KEY_PATH=self.public_path,
        ):
            call_command('generate_rsa_keys', *args, stdout=out)
        return out.getvalue()

    def test_generates_valid_key_pair(self):
        output = self._run()
        self.assertIn('succès', output)
        self.assertTrue(os.path.exists(self.private_path))
        self.assertTrue(os.path.exists(self.public_path))

        # La clé privée est chargeable et fait 2048 bits
        with open(self.private_path, 'rb') as f:
            private_key = serialization.load_pem_private_key(f.read(), password=None)
        self.assertEqual(private_key.key_size, 2048)

        # La clé publique est valide
        with open(self.public_path, 'rb') as f:
            serialization.load_pem_public_key(f.read())

    def test_does_not_overwrite_without_force(self):
        self._run()
        original = open(self.private_path, 'rb').read()

        output = self._run()
        self.assertIn('existe déjà', output)
        self.assertEqual(open(self.private_path, 'rb').read(), original)

    def test_force_overwrites_existing_key(self):
        self._run()
        original = open(self.private_path, 'rb').read()

        self._run('--force')
        self.assertNotEqual(open(self.private_path, 'rb').read(), original)
