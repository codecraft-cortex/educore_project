from django.core.management.base import BaseCommand

from students.subject_catalog_service import seed_subject_catalog


class Command(BaseCommand):
    help = "Seed / refresh le catalogue de matières secondaires Cameroun."

    def handle(self, *args, **options):
        stats = seed_subject_catalog()
        self.stdout.write(self.style.SUCCESS(
            f"Matières OK — total={stats['total_subjects']} "
            f"(créés={stats['subjects_created']}, maj={stats['subjects_updated']}, "
            f"liaisons={stats['bindings']})"
        ))
