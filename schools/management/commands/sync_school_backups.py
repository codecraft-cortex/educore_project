"""
Sauvegarde chiffrée externe : sync de tous les backups d'écoles vers S3 / HTTP.

Cron : 0 2 * * *  ./venv/bin/python manage.py sync_school_backups
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Crée les backups chiffrés par école et les pousse vers le stockage "
        "externe (S3 via SCHOOL_BACKUP_S3_BUCKET, sinon HTTP PUT "
        "SCHOOL_BACKUP_SYNC_URL). Journalise dans BackupSyncLog."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--school', help="Sous-domaine d'une seule école (défaut : toutes).",
        )

    def handle(self, *args, **options):
        from schools.models import School
        from schools.backup_sync import run_backup_sync

        schools = None
        if options['school']:
            schools = School.objects.filter(subdomain=options['school'])
            if not schools.exists():
                self.stderr.write(f"École introuvable : {options['school']}")
                return

        results = run_backup_sync(schools)
        ok = sum(1 for r in results if r.get('ok'))
        fail = len(results) - ok
        for r in results:
            label = f"école #{r.get('school_id')}"
            if r.get('ok'):
                self.stdout.write(
                    self.style.SUCCESS(f"✓ {label}: {r['filename']} → {r['dest']} ({r['size']} o)")
                )
            else:
                self.stderr.write(
                    f"✗ {label}: {r.get('dest', '?')} — {r.get('error', 'échec')}"
                )
        self.stdout.write(
            self.style.SUCCESS(f"{ok} sync(s) réussie(s), {fail} échec(s).")
        )
