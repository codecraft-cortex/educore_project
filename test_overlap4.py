import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "edupro.settings")
django.setup()

from exams.models import EmploiDuTemps
from students.models import Classe, Matiere
from accounts.models import School
import datetime

school = School.objects.first()
classe = Classe.objects.filter(school=school).first()
matiere = Matiere.objects.filter(school=school).first()

# Delete all EmploiDuTemps to avoid side effects
EmploiDuTemps.objects.all().delete()

edt1 = EmploiDuTemps.objects.create(
    school=school, classe=classe, matiere=matiere, jour=0,
    heure_debut="08:00:00", heure_fin="10:00:00",
    annee_scolaire="2025-2026", is_active=True
)

edt2 = EmploiDuTemps(
    school=school, classe=classe, matiere=matiere, jour=0,
    heure_debut=datetime.time(10, 0), heure_fin=datetime.time(12, 0),
    annee_scolaire="2025-2026", is_active=True
)
print("Conflicts 10:00-12:00:", edt2.check_conflicts())

edt3 = EmploiDuTemps(
    school=school, classe=classe, matiere=matiere, jour=0,
    heure_debut=datetime.time(10, 5), heure_fin=datetime.time(12, 0),
    annee_scolaire="2025-2026", is_active=True
)
print("Conflicts 10:05-12:00:", edt3.check_conflicts())

