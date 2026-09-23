import os
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from exams.models import EmploiDuTemps
from students.models import Classe, Matiere
from accounts.models import School

school = School.objects.first()
classe = Classe.objects.filter(school=school).first()
matiere = Matiere.objects.filter(school=school).first()

EmploiDuTemps.objects.all().delete()
edt1 = EmploiDuTemps.objects.create(
    school=school, classe=classe, matiere=matiere, jour=0,
    heure_debut="08:00:00", heure_fin="10:00:00"
)
edt2 = EmploiDuTemps(
    school=school, classe=classe, matiere=matiere, jour=0,
    heure_debut="10:00:00", heure_fin="12:00:00"
)
conflicts = edt2.check_conflicts()
print("Conflicts:", conflicts)
