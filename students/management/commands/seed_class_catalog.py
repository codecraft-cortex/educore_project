from django.core.management.base import BaseCommand

from students.catalog_service import seed_catalog
from students.subject_catalog_service import seed_subject_catalog


class Command(BaseCommand):
    help = "Seed / refresh les catalogues classes + matières secondaires Cameroun."

    def handle(self, *args, **options):
        stats = seed_catalog()
        self.stdout.write(self.style.SUCCESS(
            f"Classes OK — total={stats['total']} "
            f"(créés={stats['levels_created']}, maj={stats['levels_updated']})"
        ))
        sstats = seed_subject_catalog()
        self.stdout.write(self.style.SUCCESS(
            f"Matières OK — total={sstats['total_subjects']} "
            f"(liaisons={sstats['bindings']})"
        ))
