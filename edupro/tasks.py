"""Tâches asynchrones EduCore."""
from __future__ import annotations

import logging
from pathlib import Path

from celery import shared_task
from django.conf import settings

logger = logging.getLogger('educore')


@shared_task(bind=True, name='edupro.ping')
def ping(self):
    return {'ok': True, 'task_id': self.request.id}


@shared_task(bind=True, name='students.bulk_bulletins_pdf')
def bulk_bulletins_pdf_task(self, school_id: int, classe_id: int, periode_id: int):
    """Génère un PDF bulk bulletins sous MEDIA_ROOT/async_jobs/."""
    from core.pdf_utils import merge_pdf_bytes
    from schools.models import School
    from students.bulletin_pdf import generate_bulletin_pdf
    from students.models import Bulletin, Classe, PeriodeEvaluation

    school = School.objects.get(pk=school_id)
    classe = Classe.objects.for_school(school).get(pk=classe_id)
    periode = PeriodeEvaluation.objects.for_school(school).get(pk=periode_id)
    bulletins = list(
        Bulletin.objects.for_school(school)
        .filter(classe=classe, periode=periode)
        .select_related('student', 'periode', 'classe', 'school')
        .order_by('student__nom', 'student__prenom')
    )
    if not bulletins:
        return {'ok': False, 'error': 'Aucun bulletin', 'task_id': self.request.id}

    chunks = [generate_bulletin_pdf(b) for b in bulletins]
    pdf_bytes = merge_pdf_bytes(chunks)
    out_dir = Path(settings.MEDIA_ROOT) / 'async_jobs' / str(school_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f'bulletins_{classe_id}_{periode_id}_{self.request.id}.pdf'
    out_path.write_bytes(pdf_bytes)
    return {
        'ok': True,
        'task_id': self.request.id,
        'path': str(out_path),
        'filename': out_path.name,
        'count': len(bulletins),
    }


@shared_task(bind=True, name='accounting.reconcile_ledger')
def reconcile_ledger_task(self, school_id: int | None = None):
    from decimal import Decimal
    from django.db.models import Sum
    from accounting.models import LedgerEntry
    from finances.models import Transaction
    from schools.models import School

    qs = School.objects.filter(pk=school_id) if school_id else School.objects.filter(is_active=True)
    report = []
    for school in qs.iterator():
        tx_sum = Transaction.objects.for_school(school).filter(
            status='confirmed',
        ).exclude(tx_type='reversal').aggregate(t=Sum('amount'))['t'] or Decimal('0')
        led_sum = LedgerEntry.objects.filter(
            school=school,
            scope=LedgerEntry.SCOPE_SCHOOL,
            kind=LedgerEntry.KIND_INCOME,
            source_type='transaction',
        ).aggregate(t=Sum('amount'))['t'] or Decimal('0')
        report.append({
            'school_id': school.id,
            'tx_sum': str(tx_sum),
            'ledger_sum': str(led_sum),
            'delta': str(Decimal(tx_sum) - Decimal(led_sum)),
        })
    return {'ok': True, 'report': report, 'task_id': self.request.id}
