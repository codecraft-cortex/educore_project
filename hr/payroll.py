"""
EduCore – Paie horaire enseignants (collège / privé).

Flux :
  EDT hebdo → HeureEnseignee (planifiée) → confirmation enseignant
  → agrégation heures confirmées/ajustées × Matiere.taux_horaire → FichePaie
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, time
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from schools.models import School
from .models import (
    Contrat,
    FichePaie,
    HeureEnseignee,
    LignePaieHoraire,
    Personnel,
)


def duree_heures(heure_debut: time, heure_fin: time) -> Decimal:
    start = datetime.combine(date.min, heure_debut)
    end = datetime.combine(date.min, heure_fin)
    minutes = (end - start).total_seconds() / 60.0
    if minutes <= 0:
        return Decimal('0')
    return Decimal(str(round(minutes / 60.0, 2)))


def dates_for_weekday_in_month(year: int, month: int, weekday: int) -> list[date]:
    """
    weekday: 0=lundi … 5=samedi (aligné EmploiDuTemps.jour).
    calendar: Monday=0 … Sunday=6 — même convention.
    """
    if weekday < 0 or weekday > 5:
        return []
    days_in_month = calendar.monthrange(year, month)[1]
    out = []
    for day in range(1, days_in_month + 1):
        d = date(year, month, day)
        if d.weekday() == weekday:
            out.append(d)
    return out


@transaction.atomic
def generate_heures_from_edt(school, mois: int, annee: int) -> dict:
    """
    Matérialise les créneaux EDT actifs du mois en HeureEnseignee (statut planifiee).
    Ne crée pas de doublon (unique school+enseignant+matiere+date+heure_debut).
    """
    from exams.models import EmploiDuTemps

    if not (1 <= mois <= 12):
        raise ValueError('mois doit être entre 1 et 12')

    slots = (
        EmploiDuTemps.objects.for_school(school)
        .filter(is_active=True, enseignant__isnull=False)
        .select_related('matiere', 'classe', 'enseignant')
    )

    created = 0
    skipped = 0
    for slot in slots:
        for d in dates_for_weekday_in_month(annee, mois, slot.jour):
            hours = duree_heures(slot.heure_debut, slot.heure_fin)
            if hours <= 0:
                skipped += 1
                continue
            _, was_created = HeureEnseignee.objects.get_or_create(
                school=school,
                enseignant=slot.enseignant,
                matiere=slot.matiere,
                date=d,
                heure_debut=slot.heure_debut,
                defaults={
                    'heure_fin': slot.heure_fin,
                    'duree_heures': hours,
                    'statut': HeureEnseignee.STATUT_PLANIFIEE,
                    'source': HeureEnseignee.SOURCE_EDT,
                },
            )
            if was_created:
                created += 1
            else:
                skipped += 1

    return {'created': created, 'skipped': skipped, 'mois': mois, 'annee': annee}


def confirm_heures(school, ids: list[int], user, *, as_admin: bool = False) -> int:
    """Confirme des heures. Un enseignant ne peut confirmer que les siennes."""
    qs = HeureEnseignee.objects.for_school(school).filter(
        id__in=ids,
        statut__in=[HeureEnseignee.STATUT_PLANIFIEE, HeureEnseignee.STATUT_AJUSTEE],
    )
    if not as_admin:
        qs = qs.filter(enseignant=user)
    now = timezone.now()
    updated = 0
    for h in qs:
        h.statut = HeureEnseignee.STATUT_CONFIRMEE
        h.confirme_par = user
        h.confirme_le = now
        h.save(update_fields=['statut', 'confirme_par', 'confirme_le', 'updated_at'])
        updated += 1
    return updated


def adjust_heure(heure: HeureEnseignee, *, heure_debut=None, heure_fin=None, duree=None, notes=None):
    """Ajustement admin : met à jour horaires/durée et passe en statut ajustee."""
    if heure_debut is not None:
        heure.heure_debut = heure_debut
    if heure_fin is not None:
        heure.heure_fin = heure_fin
    if duree is not None:
        heure.duree_heures = Decimal(str(duree))
    elif heure_debut is not None or heure_fin is not None:
        heure.recalculer_duree()
    if notes is not None:
        heure.notes = notes
    heure.statut = HeureEnseignee.STATUT_AJUSTEE
    heure.save()
    return heure


def _payable_heures_qs(school, user, mois: int, annee: int):
    return (
        HeureEnseignee.objects.for_school(school)
        .filter(
            enseignant=user,
            date__year=annee,
            date__month=mois,
            statut__in=[HeureEnseignee.STATUT_CONFIRMEE, HeureEnseignee.STATUT_AJUSTEE],
        )
        .select_related('matiere', 'matiere__classe')
    )


@transaction.atomic
def build_fiche_paie_horaire(
    school,
    personnel: Personnel,
    mois: int,
    annee: int,
    *,
    primes: Decimal = Decimal('0'),
    indemnites: Decimal = Decimal('0'),
    retenues: Decimal = Decimal('0'),
    cotisations: Decimal = Decimal('0'),
    heures_sup: Decimal = Decimal('0'),
) -> FichePaie:
    """
    Agrège les heures confirmées/ajustées du mois pour le compte lié au personnel,
    crée/met à jour la FichePaie et ses LignePaieHoraire.
    """
    if not personnel.user_id:
        raise ValueError(
            "Ce personnel n'a pas de compte utilisateur lié — impossible de calculer la paie horaire."
        )

    contrat = (
        Contrat.objects.for_school(school)
        .filter(personnel=personnel, statut='actif')
        .order_by('-date_debut')
        .first()
    )
    if not contrat:
        raise ValueError("Aucun contrat actif pour ce personnel.")

    heures = list(_payable_heures_qs(school, personnel.user, mois, annee))
    by_matiere: dict[int, dict] = {}
    for h in heures:
        mid = h.matiere_id
        if mid not in by_matiere:
            taux = h.matiere.taux_horaire or Decimal('0')
            by_matiere[mid] = {
                'matiere': h.matiere,
                'classe': h.matiere.classe,
                'heures': Decimal('0'),
                'taux': taux,
            }
        by_matiere[mid]['heures'] += h.duree_heures or Decimal('0')

    salaire_base = Decimal('0')
    for row in by_matiere.values():
        salaire_base += row['heures'] * row['taux']

    net = salaire_base + primes + indemnites + heures_sup - retenues - cotisations

    fiche, _ = FichePaie.objects.update_or_create(
        school=school,
        personnel=personnel,
        mois=mois,
        annee=annee,
        defaults={
            'contrat': contrat,
            'salaire_base': salaire_base,
            'primes': primes,
            'indemnites': indemnites,
            'heures_sup': heures_sup,
            'retenues': retenues,
            'cotisations': cotisations,
            'net_a_payer': net,
        },
    )
    fiche.lignes_horaires.all().delete()
    for row in by_matiere.values():
        LignePaieHoraire.objects.create(
            school=school,
            fiche=fiche,
            matiere=row['matiere'],
            classe=row['classe'],
            heures=row['heures'],
            taux_horaire=row['taux'],
            montant=row['heures'] * row['taux'],
        )
    return fiche


@transaction.atomic
def build_fiche_paie_fixe(
    school,
    personnel: Personnel,
    mois: int,
    annee: int,
    *,
    primes=None,
    indemnites=None,
    retenues: Decimal = Decimal('0'),
    cotisations: Decimal = Decimal('0'),
    heures_sup: Decimal = Decimal('0'),
) -> FichePaie:
    """Paie mensuelle classique depuis le contrat actif."""
    contrat = (
        Contrat.objects.for_school(school)
        .filter(personnel=personnel, statut='actif')
        .order_by('-date_debut')
        .first()
    )
    if not contrat:
        raise ValueError("Aucun contrat actif pour ce personnel.")

    p = primes if primes is not None else contrat.primes
    i = indemnites if indemnites is not None else contrat.indemnites
    base = contrat.salaire_base
    net = base + p + i + heures_sup - retenues - cotisations

    fiche, _ = FichePaie.objects.update_or_create(
        school=school,
        personnel=personnel,
        mois=mois,
        annee=annee,
        defaults={
            'contrat': contrat,
            'salaire_base': base,
            'primes': p,
            'indemnites': i,
            'heures_sup': heures_sup,
            'retenues': retenues,
            'cotisations': cotisations,
            'net_a_payer': net,
        },
    )
    fiche.lignes_horaires.all().delete()
    return fiche


def generate_paie_for_school(school, mois: int, annee: int, personnel_ids=None) -> dict:
    """Génère les fiches selon school.mode_paie pour le personnel enseignant (ou liste)."""
    qs = Personnel.objects.for_school(school).filter(is_active=True, statut='actif')
    if personnel_ids:
        qs = qs.filter(id__in=personnel_ids)
    else:
        qs = qs.filter(type_personnel='enseignant')

    mode = getattr(school, 'mode_paie', School.MODE_PAIE_FIXE) or School.MODE_PAIE_FIXE
    generated = []
    errors = []
    for p in qs:
        try:
            if mode == School.MODE_PAIE_HORAIRE:
                fiche = build_fiche_paie_horaire(school, p, mois, annee)
            else:
                fiche = build_fiche_paie_fixe(school, p, mois, annee)
            generated.append(fiche.id)
        except ValueError as exc:
            errors.append({'personnel_id': p.id, 'error': str(exc)})
    return {
        'mode_paie': mode,
        'generated': len(generated),
        'fiche_ids': generated,
        'errors': errors,
    }
