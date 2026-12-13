"""
Catalogue secondaire Cameroun (francophone / anglophone / technique).
Données de référence utilisées par seed_class_catalog.
"""
import re

# group_mode: none | m1_m5 | abc | form4
# variant_mode: none | required

GROUPS_M = ['M1', 'M2', 'M3', 'M4', 'M5']
GROUPS_ABC = ['A', 'B', 'C']

# ─────────────────────────────────────────────
# Style de nommage des groupes parallèles (choisi par l'école)
#   mixed   : chiffres préfixés M (6ème M1, 6ème M12…) — comportement par défaut
#   letters : lettres uniquement   (6ème A, 6ème F…)
#   numbers : chiffres uniquement  (6ème 1, 6ème 42… sans limite)
# ─────────────────────────────────────────────
GROUP_NAMING_MIXED = 'mixed'
GROUP_NAMING_LETTERS = 'letters'
GROUP_NAMING_NUMBERS = 'numbers'

GROUP_NAMING_CHOICES = [
    (GROUP_NAMING_MIXED, 'Lettres + chiffres (ex. 6ème M1)'),
    (GROUP_NAMING_LETTERS, 'Lettres uniquement (ex. 6ème A)'),
    (GROUP_NAMING_NUMBERS, 'Chiffres uniquement (ex. 6ème 1)'),
]

# Listes proposées dans l'interface (l'admin peut toujours ajouter des codes
# personnalisés via l'API : chiffres sans limite, lettres A→Z, mixtes M1→M∞).
GROUP_LETTERS_SUGGESTED = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
GROUP_NUMBERS_SUGGESTED = [str(i) for i in range(1, 10)]

RE_GROUP_LETTERS = re.compile(r'^[A-Z]$')
RE_GROUP_NUMBERS = re.compile(r'^[0-9]+$')
RE_GROUP_MIXED = re.compile(r'^M[0-9]+$')


def groups_for_naming(naming: str = GROUP_NAMING_MIXED) -> list[str]:
    """Groupes proposés pour un style de nommage donné."""
    naming = (naming or GROUP_NAMING_MIXED).strip().lower()
    if naming == GROUP_NAMING_LETTERS:
        return list(GROUP_LETTERS_SUGGESTED)
    if naming == GROUP_NAMING_NUMBERS:
        return list(GROUP_NUMBERS_SUGGESTED)
    return list(GROUPS_M)


def is_valid_group_for_naming(group: str, naming: str = GROUP_NAMING_MIXED) -> bool:
    """Valide un code de groupe saisi selon le style de nommage de l'école."""
    g = (group or '').strip().upper()
    naming = (naming or GROUP_NAMING_MIXED).strip().lower()
    if naming == GROUP_NAMING_LETTERS:
        return bool(RE_GROUP_LETTERS.match(g))
    if naming == GROUP_NAMING_NUMBERS:
        return bool(RE_GROUP_NUMBERS.match(g)) and int(g) >= 1
    if naming == GROUP_NAMING_MIXED:
        return bool(RE_GROUP_MIXED.match(g)) and int(g[1:]) >= 1
    return False

LANG_VARIANTS = [
    ('ESP', 'Espagnol', 'language'),
    ('ALL', 'Allemand', 'language'),
    ('ITA', 'Italien', 'language'),
    ('CH', 'Chinois', 'language'),
]

SERIES_2NDE_1ERE = [
    ('A', 'Série A', 'general'),
    ('C', 'Série C', 'general'),
    ('D', 'Série D', 'general'),
]

SERIES_TLE = SERIES_2NDE_1ERE + [
    ('TI', 'Série TI', 'general'),
    ('E', 'Série E', 'general'),
]

CAP_INDUSTRIEL = [
    ('MECA', 'Mécanique Automobile', 'cap_industriel'),
    ('MEFA', 'Mécanique de Fabrication', 'cap_industriel'),
    ('ELEQ', "Électricité d'Équipement", 'cap_industriel'),
    ('ELNI', 'Électronique', 'cap_industriel'),
    ('MACO', 'Maçonnerie / Bâtiment', 'cap_industriel'),
    ('FRCL', 'Froid et Climatisation', 'cap_industriel'),
    ('CHTI', 'Chaudronnerie / Constructions métalliques', 'cap_industriel'),
    ('IS', 'Installation Sanitaire', 'cap_industriel'),
]

CAP_STT = [
    ('ESCOM', 'Employé des services comptables', 'cap_stt'),
    ('SEBU', 'Secrétariat bureautique', 'cap_stt'),
    ('ESF', 'Économie sociale et familiale', 'cap_stt'),
    ('RECU', 'Restauration / Cuisine', 'cap_stt'),
    ('VE', 'Vente et action commerciale', 'cap_stt'),
]

SERIES_F = [
    ('F1', 'Fabrication Mécanique', 'industriel'),
    ('F2', 'Électronique', 'industriel'),
    ('F3', 'Électrotechnique', 'industriel'),
    ('F4', 'Génie Civil (Bâtiment)', 'industriel'),
    ('F5', 'Froid et Climatisation', 'industriel'),
    ('F6', 'Sciences Biologiques', 'industriel'),
    ('F7', 'Biochimie', 'industriel'),
    ('F8', 'Sciences Médico-Sociales', 'industriel'),
    ('MA', 'Mécanique Automobile', 'industriel'),
    ('IH', "Industrie de l'Habillement", 'industriel'),
]

SERIES_G = [
    ('G1', 'Action et Communication Administratives', 'stt'),
    ('G2', 'Comptabilité et Gestion', 'stt'),
    ('G3', 'Action et Communication Commerciales', 'stt'),
    ('FIG', 'Fiscalité et Informatique de Gestion', 'stt'),
]

ARTS_SCIENCE = [
    ('ARTS', 'Arts', 'stream'),
    ('SCIENCE', 'Science', 'stream'),
]

# (code, system, cycle, track, label, label_en, ordre, group_mode, variant_mode, variants)
LEVELS = [
    # FR général
    ('6eme', 'fr', 'first', 'general', '6ème', '6ème', 10, 'm1_m5', 'none', []),
    ('5eme', 'fr', 'first', 'general', '5ème', '5ème', 20, 'm1_m5', 'none', []),
    ('4eme', 'fr', 'first', 'general', '4ème', '4ème', 30, 'none', 'required', LANG_VARIANTS),
    ('3eme', 'fr', 'first', 'general', '3ème', '3ème', 40, 'none', 'required', LANG_VARIANTS),
    ('2nde', 'fr', 'second', 'general', '2nde', '2nde', 50, 'none', 'required', SERIES_2NDE_1ERE),
    ('1ere', 'fr', 'second', 'general', '1ère', '1ère', 60, 'none', 'required', SERIES_2NDE_1ERE),
    ('tle', 'fr', 'second', 'general', 'Tle', 'Tle', 70, 'none', 'required', SERIES_TLE),
    # FR CAP
    ('4eme_cap', 'fr', 'first', 'technical_cap', '4ème CAP', '4ème CAP', 35, 'none', 'required', CAP_INDUSTRIEL + CAP_STT),
    ('3eme_cap', 'fr', 'first', 'technical_cap', '3ème CAP', '3ème CAP', 45, 'none', 'required', CAP_INDUSTRIEL + CAP_STT),
    # FR second cycle technique
    ('2nde_tech', 'fr', 'second', 'technical_second', '2nde Technique', '2nde Technical', 52, 'none', 'required', SERIES_F),
    ('1ere_tech', 'fr', 'second', 'technical_second', '1ère Technique', '1ère Technical', 62, 'none', 'required', SERIES_F),
    ('tle_tech', 'fr', 'second', 'technical_second', 'Tle Technique', 'Tle Technical', 72, 'none', 'required', SERIES_F),
    ('2nde_stt', 'fr', 'second', 'technical_second', '2nde STT', '2nde STT', 53, 'none', 'none', []),
    ('1ere_stt', 'fr', 'second', 'technical_second', '1ère STT', '1ère STT', 63, 'none', 'required', SERIES_G),
    ('tle_stt', 'fr', 'second', 'technical_second', 'Tle STT', 'Tle STT', 73, 'none', 'required', SERIES_G),
    # EN
    ('form1', 'en', 'first', 'general', 'Form 1', 'Form 1', 110, 'abc', 'none', []),
    ('form2', 'en', 'first', 'general', 'Form 2', 'Form 2', 120, 'abc', 'none', []),
    ('form3', 'en', 'first', 'general', 'Form 3', 'Form 3', 130, 'abc', 'none', []),
    ('form4', 'en', 'first', 'general', 'Form 4', 'Form 4', 140, 'form4', 'none', ARTS_SCIENCE),
    ('form5', 'en', 'first', 'general', 'Form 5', 'Form 5', 150, 'none', 'required', ARTS_SCIENCE),
    ('lower_sixth', 'en', 'second', 'general', 'Lower Sixth', 'Lower Sixth', 160, 'none', 'required', [
        ('LSA', 'Lower Sixth Arts', 'stream'),
        ('LSS', 'Lower Sixth Science', 'stream'),
    ]),
    ('upper_sixth', 'en', 'second', 'general', 'Upper Sixth', 'Upper Sixth', 170, 'none', 'required', [
        ('USA', 'Upper Sixth Arts', 'stream'),
        ('USS', 'Upper Sixth Science', 'stream'),
    ]),
]


def build_display_name(level_label, level_code, variant_code, variant_label, group):
    """Construit le nom affiché d'une classe concrète."""
    if level_code in ('lower_sixth', 'upper_sixth') and variant_code:
        return variant_code
    if level_code == 'form5' and variant_code:
        return f"F5 {variant_label}"
    if level_code == 'form4':
        if group:
            return f"F4 {group}"
        if variant_code:
            return f"F4 {variant_label}"
        return 'Form 4'
    if level_code.startswith('form') and group:
        short = level_label.replace('Form ', 'F')
        return f"{short} {group}"
    if group:
        return f"{level_label} {group}"
    if variant_code and level_code in ('2nde', '1ere', 'tle'):
        return f"{level_label} {variant_code}"
    if variant_code and level_code.endswith('_tech'):
        base = level_label.replace(' Technique', '')
        return f"{base} {variant_code}"
    if variant_code and level_code.endswith('_stt'):
        return f"{level_label.replace(' STT', '')} {variant_code}"
    if variant_code and level_code in ('4eme', '3eme', '4eme_cap', '3eme_cap'):
        base = '4ème' if '4eme' in level_code else '3ème'
        return f"{base} {variant_code}"
    if variant_code:
        return f"{level_label} {variant_label or variant_code}"
    return level_label
