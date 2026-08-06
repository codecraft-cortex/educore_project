"""
EduCore — Import Excel types de frais (finances).
"""
import logging

from core.excel_utils import (
    clean_cell,
    empty_import_result,
    generate_excel_template,
    parse_bool,
    parse_decimal,
    read_excel_dataframe,
    validate_required_columns,
)
from finances.models import FeeType

logger = logging.getLogger('educore')

COLONNES_REQUISES = ['name', 'amount']
COLONNES_OPTIONNELLES = ['description', 'is_recurring', 'is_active']
TEMPLATE_HEADERS = ['name', 'amount', 'description', 'is_recurring', 'is_active']
SAMPLE_ROW = ['Scolarité', '150000', 'Frais annuels', 'FALSE', 'TRUE']
FEE_ALIASES = {
    'name': [
        'nom', 'libelle', 'libellé', 'designation', 'désignation',
        'type', 'fee_type', 'type_frais', 'fee_name', 'intitule',
    ],
    'amount': [
        'montant', 'prix', 'price', 'valeur', 'sum', 'cout', 'coût',
    ],
    'description': ['desc', 'details', 'detail', 'commentaire', 'notes'],
    'is_recurring': [
        'recurring', 'recurrent', 'récurrent', 'mensuel', 'periodic',
    ],
    'is_active': ['active', 'actif', 'enabled'],
}


def generate_fee_types_template():
    return generate_excel_template(
        TEMPLATE_HEADERS,
        SAMPLE_ROW,
        sheet_title='Types de frais',
        filename_hint='import_fee_types.xlsx',
        instructions=[
            '• name* — libellé du type de frais (ex. Scolarité)',
            '• amount* — montant en FCFA (nombre)',
            '• description — texte libre',
            '• is_recurring / is_active — TRUE/FALSE',
            '• En-têtes FR acceptés : nom, montant, libellé, etc.',
        ],
    )


def import_fee_types_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=FEE_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, COLONNES_REQUISES, COLONNES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            name = clean_cell(row.get('name', ''))
            amount = parse_decimal(row.get('amount'))
            if not name:
                results['errors'].append({'ligne': ligne, 'error': 'Libellé (name) manquant.'})
                continue
            if amount is None or amount < 0:
                results['errors'].append({'ligne': ligne, 'error': 'Montant (amount) invalide.'})
                continue

            description = clean_cell(row.get('description', ''))
            is_recurring = parse_bool(row.get('is_recurring'), default=False)
            is_active = parse_bool(row.get('is_active'), default=True)

            existing = FeeType.objects.for_school(school).filter(name__iexact=name).first()
            if existing:
                if maj_existants:
                    existing.amount = amount
                    existing.description = description or existing.description
                    existing.is_recurring = is_recurring
                    existing.is_active = is_active
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                FeeType.objects.create(
                    school=school,
                    name=name,
                    amount=amount,
                    description=description,
                    is_recurring=is_recurring,
                    is_active=is_active,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import fee_types] %s créés, %s MAJ, %s ignorés, %s erreurs | %s',
        results['created'], results['updated'], results['skipped'],
        len(results['errors']), school.name,
    )
    return results
