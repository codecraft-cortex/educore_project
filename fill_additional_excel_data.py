#!/usr/bin/env python
"""
Remplit les fichiers Excel supplémentaires avec des données de test.
"""
import os
from openpyxl import load_workbook
from openpyxl.styles import Border, Side

def fill_template(filename, data_rows, start_row=5):
    """Remplit un fichier Excel existant avec des données."""
    filepath = f"/home/codecraft/Desktop/Projects/EduCore/excel_templates/{filename}"
    wb = load_workbook(filepath)
    ws = wb.active
    
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    for row_idx, row_data in enumerate(data_rows, start=start_row):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = border
    
    wb.save(filepath)
    print(f"✓ Rempli: {filename} ({len(data_rows)} lignes)")

def main():
    print("Remplissage des fichiers Excel supplémentaires avec des données de test...\n")
    
    # 08. Types de frais
    fill_template("08_types_frais.xlsx", [
        ["lycee-saint-exupery", "Scolarité 6ème", "150000", "Frais de scolarité annuel 6ème", "True", "False"],
        ["lycee-saint-exupery", "Scolarité 5ème", "150000", "Frais de scolarité annuel 5ème", "True", "False"],
        ["lycee-saint-exupery", "Scolarité 4ème", "150000", "Frais de scolarité annuel 4ème", "True", "False"],
        ["lycee-saint-exupery", "Scolarité 3ème", "150000", "Frais de scolarité annuel 3ème", "True", "False"],
        ["lycee-saint-exupery", "Scolarité Seconde", "200000", "Frais de scolarité annuel Seconde", "True", "False"],
        ["lycee-saint-exupery", "Scolarité Première", "200000", "Frais de scolarité annuel Première", "True", "False"],
        ["lycee-saint-exupery", "Scolarité Terminale", "200000", "Frais de scolarité annuel Terminale", "True", "False"],
        ["lycee-saint-exupery", "Inscription", "50000", "Frais d'inscription", "True", "False"],
        ["lycee-saint-exupery", "Tenue scolaire", "45000", "Uniforme complet", "True", "False"],
        ["lycee-saint-exupery", "Frais de dossier", "20000", "Frais administratifs", "True", "False"],
        ["lycee-saint-exupery", "Cantine mensuelle", "25000", "Repas mensuel", "True", "True"],
        ["college-victor-hugo", "Scolarité 6ème", "120000", "Frais de scolarité annuel 6ème", "True", "False"],
        ["college-victor-hugo", "Scolarité 5ème", "120000", "Frais de scolarité annuel 5ème", "True", "False"],
        ["college-victor-hugo", "Scolarité 4ème", "120000", "Frais de scolarité annuel 4ème", "True", "False"],
        ["college-victor-hugo", "Scolarité 3ème", "120000", "Frais de scolarité annuel 3ème", "True", "False"],
        ["lycee-lss", "Scolarité 6ème", "180000", "Frais de scolarité annuel 6ème", "True", "False"],
        ["lycee-lss", "Scolarité Seconde", "250000", "Frais de scolarité annuel Seconde", "True", "False"],
    ])
    
    # 09. Transactions (seront générées automatiquement après import des types de frais)
    fill_template("09_transactions.xlsx", [
        ["lycee-saint-exupery", "MAT2025001", "Scolarité 6ème", "150000", "cash", "comptable_ecole1", "2025-2026", "Paiement annuel"],
        ["lycee-saint-exupery", "MAT2025002", "Scolarité 6ème", "150000", "mobile_money", "comptable_ecole1", "2025-2026", "Paiement Mobile Money"],
        ["lycee-saint-exupery", "MAT2025003", "Scolarité 6ème", "150000", "bank", "comptable_ecole1", "2025-2026", "Virement bancaire"],
        ["lycee-saint-exupery", "MAT2025004", "Scolarité 6ème", "150000", "cash", "comptable_ecole1", "2025-2026", "Paiement espèces"],
        ["lycee-saint-exupery", "MAT2024001", "Scolarité 5ème", "150000", "cash", "comptable_ecole1", "2025-2026", "Paiement annuel"],
        ["lycee-saint-exupery", "MAT2025001", "Inscription", "50000", "cash", "comptable_ecole1", "2025-2026", "Frais inscription"],
        ["lycee-saint-exupery", "MAT2025002", "Tenue scolaire", "45000", "cash", "comptable_ecole1", "2025-2026", "Uniforme"],
        ["college-victor-hugo", "COL2025001", "Scolarité 6ème", "120000", "cash", "comptable_ecole2", "2025-2026", "Paiement annuel"],
        ["college-victor-hugo", "COL2025002", "Scolarité 6ème", "120000", "mobile_money", "comptable_ecole2", "2025-2026", "Paiement Mobile Money"],
    ])
    
    # 10. Personnel
    fill_template("10_personnel.xlsx", [
        ["lycee-saint-exupery", "PER001", "Dupont", "Jean", "M", "1985-05-15", "Yaoundé", "+237699123456", "jean.dupont@test.cm", "enseignant", "actif", "Professeur de mathématiques", "Licence Mathématiques", "Mathématiques", "2020-09-01", "prof_maths"],
        ["lycee-saint-exupery", "PER002", "Bernard", "Sophie", "F", "1988-08-22", "Douala", "+237699123457", "sophie.bernard@test.cm", "enseignant", "actif", "Professeur de français", "Licence Lettres", "Français", "2020-09-01", "prof_francais"],
        ["lycee-saint-exupery", "PER003", "Leroy", "Pierre", "M", "1982-03-10", "Yaoundé", "+237699123458", "pierre.leroy@test.cm", "enseignant", "actif", "Professeur de physique", "Master Physique", "Physique", "2021-09-01", "prof_physique"],
        ["lycee-saint-exupery", "PER004", "Durand", "Michel", "M", "1980-11-28", "Bafoussam", "+237699123459", "michel.durand@test.cm", "enseignant", "actif", "Professeur de chimie", "Licence Chimie", "Chimie", "2021-09-01", "prof_chimie"],
        ["lycee-saint-exupery", "PER005", "Robert", "Paul", "M", "1986-07-05", "Yaoundé", "+237699123460", "paul.robert@test.cm", "enseignant", "actif", "Professeur d'anglais", "Licence Anglais", "Anglais", "2022-09-01", "prof_anglais"],
        ["lycee-saint-exupery", "PER006", "Richard", "Claire", "F", "1984-02-18", "Douala", "+237699123461", "claire.richard@test.cm", "enseignant", "actif", "Professeur d'histoire", "Licence Histoire", "Histoire", "2022-09-01", "prof_histoire"],
        ["lycee-saint-exupery", "PER007", "Simon", "Luc", "M", "1983-09-12", "Yaoundé", "+237699123462", "luc.simon@test.cm", "enseignant", "actif", "Professeur de géographie", "Licence Géographie", "Géographie", "2023-09-01", "prof_geographie"],
        ["lycee-saint-exupery", "PER008", "Michel", "Anne", "F", "1987-04-25", "Yaoundé", "+237699123463", "anne.michel@test.cm", "enseignant", "actif", "Professeur de SVT", "Master SVT", "SVT", "2023-09-01", "prof_svt"],
        ["lycee-saint-exupery", "PER009", "Lefebvre", "Marc", "M", "1985-12-03", "Douala", "+237699123464", "marc.lefebvre@test.cm", "enseignant", "actif", "Professeur d'EPS", "Licence STAPS", "EPS", "2023-09-01", "prof_eps"],
        ["lycee-saint-exupery", "PER010", "Petit", "Paul", "M", "1978-06-30", "Yaoundé", "+237699123465", "paul.petit@test.cm", "surveillance", "actif", "Surveillant général", "Bac", "", "2019-09-01", "surveillant_ecole1"],
        ["lycee-saint-exupery", "PER011", "Moreau", "Jacques", "M", "1980-07-14", "Yaoundé", "+237699123466", "jacques.moreau@test.cm", "surveillance", "actif", "Surveillant adjoint", "Bac", "", "2020-09-01", "surveillant2_ecole1"],
        ["lycee-saint-exupery", "PER012", "Dubois", "Julie", "F", "1990-02-28", "Douala", "+237699123467", "julie.dubois@test.cm", "administratif", "actif", "Secrétaire", "BTS Secrétariat", "", "2022-09-01", ""],
        ["college-victor-hugo", "COL001", "Martin", "Marie", "F", "1985-05-15", "Douala", "+237688111222", "marie.martin@test.cm", "administratif", "actif", "Comptable", "Licence Comptabilité", "", "2020-09-01", "comptable_ecole2"],
        ["college-victor-hugo", "COL002", "Leroy", "Robert", "M", "1982-03-10", "Yaoundé", "+237688111223", "robert.leroy@test.cm", "enseignant", "actif", "Professeur de mathématiques", "Licence Mathématiques", "Mathématiques", "2021-09-01", "prof_maths2"],
        ["lycee-lss", "LSS001", "Garcia", "Philippe", "M", "1975-08-22", "Douala", "+237699111222", "philippe.garcia@test.cm", "direction", "actif", "Proviseur", "Doctorat", "", "2018-09-01", "admin_ecole3"],
    ])
    
    # 11. Contrats
    fill_template("11_contrats.xlsx", [
        ["lycee-saint-exupery", "PER001", "cdi", "2020-09-01", "", "300000", "50000", "20000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER002", "cdi", "2020-09-01", "", "300000", "50000", "20000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER003", "cdi", "2021-09-01", "", "320000", "50000", "20000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER004", "cdi", "2021-09-01", "", "320000", "50000", "20000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER005", "cdi", "2022-09-01", "", "280000", "40000", "15000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER006", "cdi", "2022-09-01", "", "280000", "40000", "15000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER007", "cdi", "2023-09-01", "", "280000", "40000", "15000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER008", "cdi", "2023-09-01", "", "280000", "40000", "15000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER009", "cdi", "2023-09-01", "", "250000", "30000", "10000", "Contrat CDI enseignant"],
        ["lycee-saint-exupery", "PER010", "cdi", "2019-09-01", "", "200000", "20000", "10000", "Contrat CDI surveillant"],
        ["lycee-saint-exupery", "PER011", "cdi", "2020-09-01", "", "180000", "20000", "10000", "Contrat CDI surveillant"],
        ["lycee-saint-exupery", "PER012", "cdi", "2022-09-01", "", "150000", "10000", "5000", "Contrat CDI administratif"],
        ["college-victor-hugo", "COL001", "cdi", "2020-09-01", "", "250000", "30000", "15000", "Contrat CDI comptable"],
        ["college-victor-hugo", "COL002", "cdi", "2021-09-01", "", "300000", "50000", "20000", "Contrat CDI enseignant"],
        ["lycee-lss", "LSS001", "cdi", "2018-09-01", "", "500000", "100000", "50000", "Contrat CDI proviseur"],
    ])
    
    # 12. Absences personnel
    fill_template("12_absences_personnel.xlsx", [
        ["lycee-saint-exupery", "PER001", "conge_annuel", "2025-12-20", "2026-01-03", "Congé annuel", "en_attente"],
        ["lycee-saint-exupery", "PER002", "conge_annuel", "2025-12-20", "2026-01-03", "Congé annuel", "en_attente"],
        ["lycee-saint-exupery", "PER003", "formation", "2025-10-15", "2025-10-17", "Formation pédagogique", "en_attente"],
        ["lycee-saint-exupery", "PER010", "mission", "2025-11-10", "2025-11-12", "Mission inspection", "en_attente"],
    ])
    
    # 13. Fiches de paie
    fill_template("13_fiches_paie.xlsx", [
        ["lycee-saint-exupery", "PER001", "9", "2025", "300000", "50000", "20000", "0", "0", "30000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER002", "9", "2025", "300000", "50000", "20000", "0", "0", "30000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER003", "9", "2025", "320000", "50000", "20000", "0", "0", "32000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER004", "9", "2025", "320000", "50000", "20000", "0", "0", "32000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER005", "9", "2025", "280000", "40000", "15000", "0", "0", "28000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER006", "9", "2025", "280000", "40000", "15000", "0", "0", "28000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER007", "9", "2025", "280000", "40000", "15000", "0", "0", "28000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER008", "9", "2025", "280000", "40000", "15000", "0", "0", "28000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER009", "9", "2025", "250000", "30000", "10000", "0", "0", "25000", "False", "virement", "Septembre 2025"],
        ["lycee-saint-exupery", "PER010", "9", "2025", "200000", "20000", "10000", "0", "0", "20000", "False", "cash", "Septembre 2025"],
        ["lycee-saint-exupery", "PER011", "9", "2025", "180000", "20000", "10000", "0", "0", "18000", "False", "cash", "Septembre 2025"],
        ["lycee-saint-exupery", "PER012", "9", "2025", "150000", "10000", "5000", "0", "0", "15000", "False", "virement", "Septembre 2025"],
        ["college-victor-hugo", "COL001", "9", "2025", "250000", "30000", "15000", "0", "0", "25000", "False", "virement", "Septembre 2025"],
        ["college-victor-hugo", "COL002", "9", "2025", "300000", "50000", "20000", "0", "0", "30000", "False", "virement", "Septembre 2025"],
        ["lycee-lss", "LSS001", "9", "2025", "500000", "100000", "50000", "0", "0", "50000", "False", "virement", "Septembre 2025"],
    ])
    
    # 14. Présences
    fill_template("14_presences.xlsx", [
        ["lycee-saint-exupery", "MAT2025001", "6ème A", "2025-09-15", "present", "prof_maths", ""],
        ["lycee-saint-exupery", "MAT2025002", "6ème A", "2025-09-15", "present", "prof_maths", ""],
        ["lycee-saint-exupery", "MAT2025003", "6ème B", "2025-09-15", "present", "prof_maths", ""],
        ["lycee-saint-exupery", "MAT2025004", "6ème B", "2025-09-15", "absent", "prof_maths", "Maladie"],
        ["lycee-saint-exupery", "MAT2025005", "6ème C", "2025-09-15", "present", "prof_maths", ""],
        ["lycee-saint-exupery", "MAT2025006", "6ème C", "2025-09-15", "late", "prof_maths", "Retard 10 min"],
        ["lycee-saint-exupery", "MAT2024001", "5ème A", "2025-09-15", "present", "prof_francais", ""],
        ["lycee-saint-exupery", "MAT2024002", "5ème A", "2025-09-15", "present", "prof_francais", ""],
        ["lycee-saint-exupery", "MAT2024003", "5ème B", "2025-09-15", "present", "prof_francais", ""],
        ["lycee-saint-exupery", "MAT2024004", "5ème B", "2025-09-15", "excused", "prof_francais", "Excuse médicale"],
        ["lycee-saint-exupery", "MAT2023001", "4ème A", "2025-09-15", "present", "prof_physique", ""],
        ["lycee-saint-exupery", "MAT2023002", "4ème A", "2025-09-15", "present", "prof_physique", ""],
        ["lycee-saint-exupery", "MAT2023003", "4ème B", "2025-09-15", "present", "prof_chimie", ""],
        ["lycee-saint-exupery", "MAT2023004", "4ème B", "2025-09-15", "present", "prof_chimie", ""],
        ["college-victor-hugo", "COL2025001", "6ème A", "2025-09-15", "present", "prof_maths2", ""],
        ["college-victor-hugo", "COL2025002", "6ème A", "2025-09-15", "present", "prof_maths2", ""],
        ["college-victor-hugo", "COL2025003", "6ème B", "2025-09-15", "present", "prof_francais2", ""],
        ["lycee-lss", "LSS2025001", "6ème A", "2025-09-15", "present", "prof_maths", ""],
        ["lycee-lss", "LSS2025002", "6ème B", "2025-09-15", "present", "prof_francais", ""],
    ])
    
    # 15. Articles stock
    fill_template("15_articles_stock.xlsx", [
        ["lycee-saint-exupery", "Uniforme 6ème garçon", "UNIF6G", "uniforme", "Tenue scolaire garçon 6ème", "100", "20", "15000", "20000", "True"],
        ["lycee-saint-exupery", "Uniforme 6ème fille", "UNIF6F", "uniforme", "Tenue scolaire fille 6ème", "100", "20", "15000", "20000", "True"],
        ["lycee-saint-exupery", "Uniforme 5ème garçon", "UNIF5G", "uniforme", "Tenue scolaire garçon 5ème", "80", "15", "15000", "20000", "True"],
        ["lycee-saint-exupery", "Uniforme 5ème fille", "UNIF5F", "uniforme", "Tenue scolaire fille 5ème", "80", "15", "15000", "20000", "True"],
        ["lycee-saint-exupery", "Manuel Mathématiques 6ème", "LIVMATH6", "livre", "Manuel de mathématiques 6ème", "50", "10", "8000", "12000", "True"],
        ["lycee-saint-exupery", "Manuel Français 6ème", "LIVFR6", "livre", "Manuel de français 6ème", "50", "10", "7500", "11000", "True"],
        ["lycee-saint-exupery", "Cahier 96 pages", "CAH96", "fourniture", "Cahier 96 pages grand format", "200", "50", "500", "750", "True"],
        ["lycee-saint-exupery", "Stylo bleu", "STYB", "fourniture", "Stylo encre bleue", "300", "100", "200", "300", "True"],
        ["lycee-saint-exupery", "Crayon papier", "CRAY", "fourniture", "Crayon papier HB", "300", "100", "150", "250", "True"],
        ["college-victor-hugo", "Uniforme 6ème garçon", "UNIF6G", "uniforme", "Tenue scolaire garçon 6ème", "60", "15", "15000", "20000", "True"],
        ["college-victor-hugo", "Uniforme 6ème fille", "UNIF6F", "uniforme", "Tenue scolaire fille 6ème", "60", "15", "15000", "20000", "True"],
        ["lycee-lss", "Uniforme Seconde garçon", "UNIF2G", "uniforme", "Tenue scolaire garçon Seconde", "50", "10", "18000", "25000", "True"],
    ])
    
    # 16. Mouvements stock
    fill_template("16_mouvements_stock.xlsx", [
        ["lycee-saint-exupery", "Uniforme 6ème garçon", "entree", "50", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Uniforme 6ème fille", "entree", "50", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Uniforme 5ème garçon", "entree", "40", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Uniforme 5ème fille", "entree", "40", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Manuel Mathématiques 6ème", "entree", "30", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Manuel Français 6ème", "entree", "30", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Cahier 96 pages", "entree", "100", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Stylo bleu", "entree", "150", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Crayon papier", "entree", "150", "Réception fournisseur", "comptable_ecole1"],
        ["lycee-saint-exupery", "Uniforme 6ème garçon", "sortie", "5", "Vente élève", "comptable_ecole1"],
        ["lycee-saint-exupery", "Uniforme 6ème fille", "sortie", "5", "Vente élève", "comptable_ecole1"],
        ["college-victor-hugo", "Uniforme 6ème garçon", "entree", "30", "Réception fournisseur", "comptable_ecole2"],
        ["college-victor-hugo", "Uniforme 6ème fille", "entree", "30", "Réception fournisseur", "comptable_ecole2"],
    ])
    
    # 17. Salles
    fill_template("17_salles.xlsx", [
        ["lycee-saint-exupery", "Salle A", "40", "Salle normale", "True"],
        ["lycee-saint-exupery", "Salle B", "40", "Salle normale", "True"],
        ["lycee-saint-exupery", "Salle C", "40", "Salle normale", "True"],
        ["lycee-saint-exupery", "Amphithéâtre 1", "100", "Amphithéâtre", "True"],
        ["lycee-saint-exupery", "Labo Physique", "30", "Laboratoire", "True"],
        ["lycee-saint-exupery", "Labo Chimie", "30", "Laboratoire", "True"],
        ["lycee-saint-exupery", "Salle informatique", "25", "Salle informatique", "True"],
        ["college-victor-hugo", "Salle 1", "35", "Salle normale", "True"],
        ["college-victor-hugo", "Salle 2", "35", "Salle normale", "True"],
        ["college-victor-hugo", "Salle 3", "35", "Salle normale", "True"],
        ["lycee-lss", "Salle Alpha", "45", "Salle normale", "True"],
        ["lycee-lss", "Salle Beta", "45", "Salle normale", "True"],
        ["lycee-lss", "Amphithéâtre A", "120", "Amphithéâtre", "True"],
    ])
    
    # 18. Sessions d'examen
    fill_template("18_sessions_examen.xlsx", [
        ["lycee-saint-exupery", "Composition T1 2025-2026", "composition", "2025-2026", "2025-11-15", "2025-11-20", "Composition du premier trimestre", "True"],
        ["lycee-saint-exupery", "Composition T2 2025-2026", "composition", "2025-2026", "2026-03-15", "2026-03-20", "Composition du deuxième trimestre", "True"],
        ["lycee-saint-exupery", "Composition T3 2025-2026", "composition", "2025-2026", "2026-06-15", "2026-06-20", "Composition du troisième trimestre", "True"],
        ["lycee-saint-exupery", "BEPC 2026", "bepc", "2025-2026", "2026-06-01", "2026-06-15", "Examen BEPC officiel", "True"],
        ["lycee-saint-exupery", "BAC 2026", "bac", "2025-2026", "2026-06-01", "2026-06-20", "Examen BAC officiel", "True"],
        ["college-victor-hugo", "Composition T1 2025-2026", "composition", "2025-2026", "2025-11-15", "2025-11-20", "Composition du premier trimestre", "True"],
        ["college-victor-hugo", "BEPC 2026", "bepc", "2025-2026", "2026-06-01", "2026-06-15", "Examen BEPC officiel", "True"],
        ["lycee-lss", "Composition T1 2025-2026", "composition", "2025-2026", "2025-11-15", "2025-11-20", "Composition du premier trimestre", "True"],
        ["lycee-lss", "BAC 2026", "bac", "2025-2026", "2026-06-01", "2026-06-20", "Examen BAC officiel", "True"],
    ])
    
    # 19. Épreuves
    fill_template("19_epreuves.xlsx", [
        ["lycee-saint-exupery", "Composition T1 2025-2026", "Mathématiques", "6ème A", "Salle A", "surveillant_ecole1", "2025-11-16", "08:00", "10:00", "120", "4"],
        ["lycee-saint-exupery", "Composition T1 2025-2026", "Français", "6ème A", "Salle A", "surveillant_ecole1", "2025-11-16", "10:30", "12:30", "120", "4"],
        ["lycee-saint-exupery", "Composition T1 2025-2026", "Mathématiques", "6ème B", "Salle B", "surveillant2_ecole1", "2025-11-16", "08:00", "10:00", "120", "4"],
        ["lycee-saint-exupery", "Composition T1 2025-2026", "Français", "6ème B", "Salle B", "surveillant2_ecole1", "2025-11-16", "10:30", "12:30", "120", "4"],
        ["lycee-saint-exupery", "Composition T1 2025-2026", "Physique", "4ème A", "Labo Physique", "surveillant_ecole1", "2025-11-17", "08:00", "10:00", "120", "3"],
        ["lycee-saint-exupery", "Composition T1 2025-2026", "Chimie", "4ème B", "Labo Chimie", "surveillant2_ecole1", "2025-11-17", "08:00", "10:00", "120", "3"],
        ["lycee-saint-exupery", "BAC 2026", "Mathématiques", "Terminale A3", "Amphithéâtre 1", "surveillant_ecole1", "2026-06-05", "08:00", "12:00", "240", "5"],
        ["lycee-saint-exupery", "BAC 2026", "Philosophie", "Terminale A3", "Amphithéâtre 1", "surveillant_ecole1", "2026-06-06", "08:00", "12:00", "240", "4"],
        ["college-victor-hugo", "Composition T1 2025-2026", "Mathématiques", "6ème A", "Salle 1", "comptable_ecole2", "2025-11-16", "08:00", "10:00", "120", "4"],
        ["lycee-lss", "Composition T1 2025-2026", "Mathématiques", "6ème A", "Salle Alpha", "admin_ecole3", "2025-11-16", "08:00", "10:00", "120", "4"],
    ])
    
    # 20. Emploi du temps
    fill_template("20_emploi_du_temps.xlsx", [
        ["lycee-saint-exupery", "6ème A", "Mathématiques", "prof_maths", "Salle A", "0", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-saint-exupery", "6ème A", "Français", "prof_francais", "Salle A", "0", "10:30", "12:30", "2025-2026", "True"],
        ["lycee-saint-exupery", "6ème A", "Mathématiques", "prof_maths", "Salle A", "1", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-saint-exupery", "6ème A", "Anglais", "prof_anglais", "Salle A", "1", "10:30", "12:30", "2025-2026", "True"],
        ["lycee-saint-exupery", "6ème B", "Mathématiques", "prof_maths", "Salle B", "0", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-saint-exupery", "6ème B", "Français", "prof_francais", "Salle B", "0", "10:30", "12:30", "2025-2026", "True"],
        ["lycee-saint-exupery", "4ème A", "Physique", "prof_physique", "Labo Physique", "2", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-saint-exupery", "4ème B", "Chimie", "prof_chimie", "Labo Chimie", "2", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-saint-exupery", "3ème A", "Histoire", "prof_histoire", "Salle C", "3", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-saint-exupery", "3ème B", "Géographie", "prof_geographie", "Salle C", "3", "08:00", "10:00", "2025-2026", "True"],
        ["college-victor-hugo", "6ème A", "Mathématiques", "prof_maths2", "Salle 1", "0", "08:00", "10:00", "2025-2026", "True"],
        ["college-victor-hugo", "6ème A", "Français", "prof_francais2", "Salle 1", "1", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-lss", "6ème A", "Mathématiques", "prof_maths", "Salle Alpha", "0", "08:00", "10:00", "2025-2026", "True"],
        ["lycee-lss", "6ème A", "Français", "prof_francais", "Salle Alpha", "1", "08:00", "10:00", "2025-2026", "True"],
    ])
    
    # 21. Matières
    fill_template("21_matieres.xlsx", [
        ["lycee-saint-exupery", "6ème A", "Mathématiques", "MATH", "4", "prof_maths", "True"],
        ["lycee-saint-exupery", "6ème A", "Français", "FR", "4", "prof_francais", "True"],
        ["lycee-saint-exupery", "6ème A", "Anglais", "ENG", "3", "prof_anglais", "True"],
        ["lycee-saint-exupery", "6ème A", "Histoire-Géographie", "HG", "2", "prof_histoire", "True"],
        ["lycee-saint-exupery", "6ème A", "SVT", "SVT", "2", "prof_svt", "True"],
        ["lycee-saint-exupery", "6ème A", "EPS", "EPS", "2", "prof_eps", "True"],
        ["lycee-saint-exupery", "6ème B", "Mathématiques", "MATH", "4", "prof_maths", "True"],
        ["lycee-saint-exupery", "6ème B", "Français", "FR", "4", "prof_francais", "True"],
        ["lycee-saint-exupery", "4ème A", "Mathématiques", "MATH", "4", "prof_maths", "True"],
        ["lycee-saint-exupery", "4ème A", "Physique-Chimie", "PC", "4", "prof_physique", "True"],
        ["lycee-saint-exupery", "4ème B", "Mathématiques", "MATH", "4", "prof_maths", "True"],
        ["lycee-saint-exupery", "4ème B", "Physique-Chimie", "PC", "4", "prof_chimie", "True"],
        ["lycee-saint-exupery", "3ème A", "Mathématiques", "MATH", "4", "prof_maths", "True"],
        ["lycee-saint-exupery", "3ème A", "Physique-Chimie", "PC", "4", "prof_physique", "True"],
        ["college-victor-hugo", "6ème A", "Mathématiques", "MATH", "4", "prof_maths2", "True"],
        ["college-victor-hugo", "6ème A", "Français", "FR", "4", "prof_francais2", "True"],
        ["lycee-lss", "6ème A", "Mathématiques", "MATH", "4", "prof_maths", "True"],
        ["lycee-lss", "6ème A", "Français", "FR", "4", "prof_francais", "True"],
    ])
    
    # 22. Périodes d'évaluation
    fill_template("22_periodes_evaluation.xlsx", [
        ["lycee-saint-exupery", "Trimestre 1", "trimestre", "1", "2025-2026", "2025-09-01", "2025-12-15", "True"],
        ["lycee-saint-exupery", "Trimestre 2", "trimestre", "2", "2025-2026", "2026-01-01", "2026-03-31", "True"],
        ["lycee-saint-exupery", "Trimestre 3", "trimestre", "3", "2025-2026", "2026-04-01", "2026-06-30", "True"],
        ["college-victor-hugo", "Trimestre 1", "trimestre", "1", "2025-2026", "2025-09-01", "2025-12-15", "True"],
        ["college-victor-hugo", "Trimestre 2", "trimestre", "2", "2025-2026", "2026-01-01", "2026-03-31", "True"],
        ["college-victor-hugo", "Trimestre 3", "trimestre", "3", "2025-2026", "2026-04-01", "2026-06-30", "True"],
        ["lycee-lss", "Trimestre 1", "trimestre", "1", "2025-2026", "2025-09-01", "2025-12-15", "True"],
        ["lycee-lss", "Trimestre 2", "trimestre", "2", "2025-2026", "2026-01-01", "2026-03-31", "True"],
        ["lycee-lss", "Trimestre 3", "trimestre", "3", "2025-2026", "2026-04-01", "2026-06-30", "True"],
    ])
    
    print("\n✓ Tous les fichiers Excel supplémentaires ont été remplis avec des données de test!")
    print("\nDonnées générées:")
    print("- 16 types de frais")
    print("- 9 transactions")
    print("- 15 membres du personnel")
    print("- 15 contrats")
    print("- 4 absences")
    print("- 15 fiches de paie")
    print("- 20 présences")
    print("- 12 articles de stock")
    print("- 14 mouvements de stock")
    print("- 13 salles")
    print("- 9 sessions d'examen")
    print("- 10 épreuves")
    print("- 14 créneaux emploi du temps")
    print("- 18 matières")
    print("- 9 périodes d'évaluation")

if __name__ == "__main__":
    main()
