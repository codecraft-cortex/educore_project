"""
EduCore — Import Excel articles stock.
"""
import logging

from core.excel_utils import (
    clean_cell,
    empty_import_result,
    generate_excel_template,
    parse_bool,
    parse_decimal,
    parse_int,
    read_excel_dataframe,
    validate_required_columns,
)
from stock.models import ArticleStock

logger = logging.getLogger('educore')

COLONNES_REQUISES = ['nom', 'categorie']
COLONNES_OPTIONNELLES = [
    'reference', 'description', 'quantite_actuelle',
    'seuil_alerte', 'prix_achat', 'prix_vente', 'is_active',
]
TEMPLATE_HEADERS = [
    'Nom', 'Reference', 'Categorie', 'Description',
    'Quantite actuelle', 'Seuil alerte', 'Prix achat', 'Prix vente', 'Actif',
]
SAMPLE_ROW = ['Chemise garçon', 'UNI-001', 'uniforme', 'Taille M', '50', '10', '3500', '5000', 'TRUE']
STOCK_ALIASES = {
    'nom': ['name', 'article', 'designation', 'libellé', 'libelle', 'item'],
    'reference': ['ref', 'sku', 'code', 'code_article', 'barcode'],
    'categorie': ['catégorie', 'category', 'cat', 'type', 'type_article'],
    'description': ['desc', 'details', 'detail', 'notes'],
    'quantite_actuelle': [
        'quantite', 'quantité', 'qty', 'quantity', 'stock', 'qte', 'qté',
        'quantite actuelle',
    ],
    'seuil_alerte': [
        'seuil', 'alert_threshold', 'min_stock', 'stock_min', 'reorder_level',
        'seuil alerte',
    ],
    'prix_achat': ['purchase_price', 'cout', 'coût', 'buy_price', 'pa', 'prix achat'],
    'prix_vente': ['sale_price', 'sell_price', 'pv', 'prix', 'prix vente'],
    'is_active': ['active', 'actif', 'enabled'],
}

VALID_CATEGORIES = {c[0] for c in ArticleStock.CATEGORIE_CHOICES}
CATEGORY_ALIASES = {
    'uniforme': ['uniform', 'uniforms', 'tenue'],
    'livre': ['book', 'books', 'manuel', 'manuels'],
    'materiel': ['matériel', 'material', 'equipment', 'equipement'],
    'fourniture': ['supplies', 'supply', 'fournitures'],
    'autre': ['other', 'others', 'divers', 'misc'],
}


def _normalize_categorie(raw):
    key = clean_cell(raw).lower()
    if not key:
        return 'autre'
    if key in VALID_CATEGORIES:
        return key
    from core.excel_utils import normalize_header
    n = normalize_header(key)
    for canonical, alts in CATEGORY_ALIASES.items():
        if n == canonical or n in {normalize_header(a) for a in alts}:
            return canonical
    return key


def generate_stock_articles_template():
    return generate_excel_template(
        TEMPLATE_HEADERS,
        SAMPLE_ROW,
        sheet_title='Articles',
        filename_hint='import_stock_articles.xlsx',
        instructions=[
            '• nom* — libellé article',
            '• categorie* — uniforme | livre | materiel | fourniture | autre',
            '• reference — optionnel (SKU)',
            '• quantite_actuelle, seuil_alerte, prix_achat, prix_vente',
            '• is_active — TRUE/FALSE (défaut TRUE)',
        ],
    )


def import_stock_articles_from_file(fichier, school, maj_existants=True):
    df, err = read_excel_dataframe(fichier, aliases=STOCK_ALIASES)
    if err:
        return err

    col_err = validate_required_columns(df, COLONNES_REQUISES, COLONNES_OPTIONNELLES)
    if col_err:
        return col_err

    results = empty_import_result(len(df))

    for index, row in df.iterrows():
        ligne = index + 2
        try:
            nom = clean_cell(row.get('nom', ''))
            categorie = _normalize_categorie(row.get('categorie', 'autre'))
            if not nom:
                results['errors'].append({'ligne': ligne, 'error': 'Nom manquant.'})
                continue
            if categorie not in VALID_CATEGORIES:
                results['errors'].append({
                    'ligne': ligne,
                    'error': (
                        f'Catégorie invalide ({categorie}). '
                        f'Valeurs : {", ".join(sorted(VALID_CATEGORIES))}.'
                    ),
                })
                continue

            reference = clean_cell(row.get('reference', ''))
            description = clean_cell(row.get('description', ''))
            quantite = parse_int(row.get('quantite_actuelle'), default=0) or 0
            seuil = parse_int(row.get('seuil_alerte'), default=10) or 10
            prix_achat = parse_decimal(row.get('prix_achat'), default=0) or 0
            prix_vente = parse_decimal(row.get('prix_vente'), default=0) or 0
            is_active = parse_bool(row.get('is_active'), default=True)

            if reference:
                existing = ArticleStock.objects.for_school(school).filter(
                    nom__iexact=nom, reference__iexact=reference,
                ).first()
            else:
                existing = ArticleStock.objects.for_school(school).filter(
                    nom__iexact=nom, reference='',
                ).first()

            if existing:
                if maj_existants:
                    existing.categorie = categorie
                    existing.description = description or existing.description
                    existing.quantite_actuelle = quantite
                    existing.seuil_alerte = seuil
                    existing.prix_achat = prix_achat
                    existing.prix_vente = prix_vente
                    existing.is_active = is_active
                    if reference:
                        existing.reference = reference
                    existing.save()
                    results['updated'] += 1
                else:
                    results['skipped'] += 1
            else:
                ArticleStock.objects.create(
                    school=school,
                    nom=nom,
                    reference=reference,
                    categorie=categorie,
                    description=description,
                    quantite_actuelle=quantite,
                    seuil_alerte=seuil,
                    prix_achat=prix_achat,
                    prix_vente=prix_vente,
                    is_active=is_active,
                )
                results['created'] += 1
        except Exception as e:
            results['errors'].append({'ligne': ligne, 'error': str(e)})

    logger.info(
        '[Import stock] %s créés, %s MAJ, %s ignorés | %s',
        results['created'], results['updated'], results['skipped'], school.name,
    )
    return results
