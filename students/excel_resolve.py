"""
EduCore — Résolution élèves + parsing statut présence pour imports Excel.
"""
from __future__ import annotations

from datetime import datetime, time

from core.excel_utils import clean_cell
from students.models import Student


def resolve_student(school, *, matricule='', nom='', prenom='', classe_obj=None):
    """
    Résout un élève dans l'école.
    1. Si matricule → Student by matricule
    2. Sinon si nom+prenom → filtre iexact ; si classe_obj aussi filtre classe ;
       exactement 1 match → retourne ; 0 ou >1 → None
    """
    mat = clean_cell(matricule)
    if mat:
        return Student.objects.for_school(school).filter(matricule__iexact=mat).first()

    n = clean_cell(nom)
    p = clean_cell(prenom)
    if not n or not p:
        return None

    qs = Student.objects.for_school(school).filter(nom__iexact=n, prenom__iexact=p)
    if classe_obj is not None:
        qs = qs.filter(classe=classe_obj)
    matches = list(qs[:2])
    if len(matches) == 1:
        return matches[0]
    return None


def parse_status_attendance(value):
    """
    present | absent | late | excused
    Aliases : P/A/R/E, Présent, Absent, Retard, Excusé, etc.
    """
    s = clean_cell(value).lower()
    if not s:
        return None
    aliases = {
        'present': 'present',
        'présent': 'present',
        'p': 'present',
        'absent': 'absent',
        'a': 'absent',
        'late': 'late',
        'retard': 'late',
        'en retard': 'late',
        'r': 'late',
        'excused': 'excused',
        'excusé': 'excused',
        'excuse': 'excused',
        'absent excuse': 'excused',
        'absent excusé': 'excused',
        'e': 'excused',
    }
    return aliases.get(s)


def parse_excel_date(value):
    """JJ/MM/AAAA, AAAA-MM-JJ, etc. → date ou None."""
    s = clean_cell(value)
    if not s:
        return None
    # Pandas parfois sérialise déjà en ISO
    if ' ' in s:
        s = s.split(' ')[0]
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d.%m.%Y', '%m/%d/%Y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def parse_excel_time(value):
    """HH:MM ou HH:MM:SS → time ou None."""
    s = clean_cell(value)
    if not s:
        return None
    if ' ' in s and ':' in s:
        # éventuel datetime string
        s = s.split(' ')[-1]
    for fmt in ('%H:%M:%S', '%H:%M', '%Hh%M', '%H.%M'):
        try:
            return datetime.strptime(s, fmt).time()
        except ValueError:
            continue
    # Excel numeric-ish "8:00"
    parts = s.replace('h', ':').replace('.', ':').split(':')
    try:
        if len(parts) >= 2:
            return time(int(parts[0]), int(parts[1]))
    except (ValueError, TypeError):
        pass
    return None
