"""
Portail élève / parent — serializers légers.
"""
from rest_framework import serializers

from students.models import Note, Student


class PortalStudentSerializer(serializers.ModelSerializer):
    classe_nom = serializers.CharField(source='classe.nom', read_only=True, default='')

    class Meta:
        model = Student
        fields = [
            'id', 'matricule', 'nom', 'prenom', 'sexe',
            'classe', 'classe_nom', 'annee_scolaire', 'status',
        ]


class PortalLinkSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    student_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=['student', 'parent'])

    def validate(self, data):
        request = self.context['request']
        school = request.school

        try:
            student = Student.objects.for_school(school).get(pk=data['student_id'])
        except Student.DoesNotExist as exc:
            raise serializers.ValidationError({'student_id': 'Élève introuvable.'}) from exc

        from accounts.models import CustomUser
        try:
            user = CustomUser.objects.get(pk=data['user_id'])
        except CustomUser.DoesNotExist as exc:
            raise serializers.ValidationError({'user_id': 'Utilisateur introuvable.'}) from exc

        if user.role == 'super_admin':
            raise serializers.ValidationError({'user_id': 'Compte plateforme non éligible.'})

        data['student'] = student
        data['user'] = user
        return data


class PortalNoteSerializer(serializers.ModelSerializer):
    matiere_nom = serializers.CharField(source='matiere.nom', read_only=True)
    periode_nom = serializers.CharField(source='periode.nom', read_only=True)
    note_sur_20 = serializers.FloatField(read_only=True)

    class Meta:
        model = Note
        fields = [
            'id', 'student', 'matiere', 'matiere_nom', 'periode', 'periode_nom',
            'note', 'note_max', 'note_sur_20', 'appreciation',
        ]
