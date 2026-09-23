#!/bin/bash

# Activer l'environnement virtuel si présent
if [ -d "venv" ]; then
    source venv/bin/activate
fi

echo "=========================================================="
echo "🚀 DÉMARRAGE DU PEUPLEMENT COMPLET DE LA BASE DE DONNÉES 🚀"
echo "=========================================================="

echo -e "\n--- 1. PRE-REQUIS ET CONFIGURATION ---"
python manage.py generate_rsa_keys
python manage.py sync_platform_admins

echo -e "\n--- 2. INITIALISATION DES CATALOGUES ---"
python manage.py seed_class_catalog
python manage.py seed_subject_catalog

echo -e "\n--- 3. IMPORTATION DES DONNÉES EXCEL DE BASE ---"
# Ordre très important pour respecter les clés étrangères
echo "> Écoles..."
python manage.py import_excel_schools

echo "> Utilisateurs..."
python manage.py import_excel_users

echo "> Affiliations (Utilisateurs <-> Écoles)..."
python manage.py import_excel_affiliations

echo "> Niveaux..."
python manage.py import_excel_niveaux

echo "> Séries..."
python manage.py import_excel_series

echo "> Classes..."
python manage.py import_excel_classes

echo "> Élèves..."
python manage.py import_excel_students

echo -e "\n--- 4. PEUPLEMENT DES AUTRES MODULES (DÉMO) ---"
# Ma commande de seeding global corrigée pour remplir les notes, présences, stocks, RH, et finances
python manage.py seed_demo_data

echo -e "\n=========================================================="
echo "✅ PEUPLEMENT TERMINÉ AVEC SUCCÈS ! ✅"
echo "=========================================================="
