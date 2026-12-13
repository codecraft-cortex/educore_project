"""Agrégats comptables école / plateforme."""
from __future__ import annotations

from decimal import Decimal
from datetime import date

from django.db.models import Sum


def _dec(v) -> Decimal:
    try:
        return Decimal(v or 0)
    except Exception:
        return Decimal(0)


def school_accounting_summary(school, date_from: date | None = None, date_to: date | None = None):
    from finances.models import Transaction
    from hr.models import FichePaie
    from accounting.models import LedgerEntry

    tx = Transaction.objects.for_school(school)
    if date_from:
        tx = tx.filter(created_at__date__gte=date_from)
    if date_to:
        tx = tx.filter(created_at__date__lte=date_to)
    income_fees = _dec(tx.aggregate(t=Sum('amount'))['t'])

    paie = FichePaie.objects.for_school(school).filter(is_paid=True)
    if date_from:
        paie = paie.filter(paid_at__date__gte=date_from)
    if date_to:
        paie = paie.filter(paid_at__date__lte=date_to)
    expense_payroll = _dec(paie.aggregate(t=Sum('net_a_payer'))['t'])

    manual = LedgerEntry.objects.filter(school=school, scope=LedgerEntry.SCOPE_SCHOOL)
    if date_from:
        manual = manual.filter(entry_date__gte=date_from)
    if date_to:
        manual = manual.filter(entry_date__lte=date_to)
    # Exclure les écritures auto liées aux TX (évite double-counting avec income_fees)
    manual = manual.exclude(source_type='transaction')
    manual_income = _dec(
        manual.filter(kind=LedgerEntry.KIND_INCOME).aggregate(t=Sum('amount'))['t']
    )
    manual_expense = _dec(
        manual.filter(kind=LedgerEntry.KIND_EXPENSE).aggregate(t=Sum('amount'))['t']
    )

    income = income_fees + manual_income
    expense = expense_payroll + manual_expense
    return {
        'income': float(income),
        'expense': float(expense),
        'profit': float(income - expense),
        'breakdown': {
            'fees_and_sales': float(income_fees),
            'manual_income': float(manual_income),
            'payroll': float(expense_payroll),
            'manual_expense': float(manual_expense),
        },
    }


def platform_accounting_summary(date_from: date | None = None, date_to: date | None = None):
    from schools.models import Subscription
    from accounting.models import LedgerEntry

    subs = Subscription.objects.all()
    if date_from:
        subs = subs.filter(last_renewed_at__date__gte=date_from)
    if date_to:
        subs = subs.filter(last_renewed_at__date__lte=date_to)
    income_subs = _dec(subs.aggregate(t=Sum('amount_paid'))['t'])

    manual = LedgerEntry.objects.filter(scope=LedgerEntry.SCOPE_PLATFORM, school__isnull=True)
    if date_from:
        manual = manual.filter(entry_date__gte=date_from)
    if date_to:
        manual = manual.filter(entry_date__lte=date_to)
    manual_income = _dec(
        manual.filter(kind=LedgerEntry.KIND_INCOME).aggregate(t=Sum('amount'))['t']
    )
    manual_expense = _dec(
        manual.filter(kind=LedgerEntry.KIND_EXPENSE).aggregate(t=Sum('amount'))['t']
    )

    income = income_subs + manual_income
    expense = manual_expense
    return {
        'income': float(income),
        'expense': float(expense),
        'profit': float(income - expense),
        'breakdown': {
            'subscriptions': float(income_subs),
            'manual_income': float(manual_income),
            'manual_expense': float(manual_expense),
        },
    }
