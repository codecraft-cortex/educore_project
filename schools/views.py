"""
Gescole – Vues Schools, Subscription, Parrainage
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from core.permissions import IsSchoolAdmin, IsSameSchool
from .models import School, Subscription, Referral
from .serializers import (
    SchoolSerializer, SubscriptionSerializer,
    RenewSubscriptionSerializer, ApplyReferralSerializer,
    ReferralSerializer,
)

logger = logging.getLogger('gescole')


# ─────────────────────────────────────────────
# Profil école
# ─────────────────────────────────────────────
class SchoolProfileView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool]

    def get(self, request):
        return Response(SchoolSerializer(request.school).data)

    def patch(self, request):
        s = SchoolSerializer(request.school, data=request.data, partial=True)
        if not s.is_valid():
            return Response(s.errors, status=400)
        s.validated_data.pop('subdomain', None)
        s.save()
        return Response(s.data)


# ─────────────────────────────────────────────
# Abonnement
# ─────────────────────────────────────────────
class SubscriptionStatusView(APIView):
    permission_classes = [IsAuthenticated, IsSameSchool]

    def get(self, request):
        sub = getattr(request.school, 'subscription', None)
        if not sub:
            return Response({"error": "Aucun abonnement trouvé."}, status=404)
        return Response({
            "subscription":    SubscriptionSerializer(sub).data,
            "school":          SchoolSerializer(request.school).data,
        })


class RenewSubscriptionView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        """Prévisualiser les plans disponibles et leurs prix."""
        sub = getattr(request.school, 'subscription', None)
        if not sub:
            return Response({"error": "Aucun abonnement trouvé."}, status=404)
        return Response({
            "school":         request.school.name,
            "renewal_info":   sub.get_renewal_info(),
        })

    def post(self, request):
        """Effectuer le renouvellement."""
        sub = getattr(request.school, 'subscription', None)
        if not sub:
            return Response({"error": "Aucun abonnement trouvé."}, status=404)

        s = RenewSubscriptionSerializer(
            data=request.data, context={'request': request}
        )
        if not s.is_valid():
            return Response(s.errors, status=400)

        data = s.validated_data
        try:
            result = sub.renew(
                plan=data['plan'],
                payment_amount=data['payment_amount'],
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        logger.info(
            f"[Subscription] Renouvellement #{sub.renewal_count} | "
            f"{request.school.name} | {data['plan']} | "
            f"{data['payment_amount']} FCFA"
        )

        return Response({
            "success":       True,
            "message":       result['message'],
            "plan":          result['plan'],
            "new_end_date":  result['new_end_date'],
            "amount_paid":   result['amount_paid'],
            "duration_days": result['duration_days'],
            "bonus_days":    result['bonus_days'],
            "subscription":  SubscriptionSerializer(sub).data,
        })


# ─────────────────────────────────────────────
# Parrainage
# ─────────────────────────────────────────────
class ReferralStatusView(APIView):
    """Statut et progression du parrainage de l'école."""
    permission_classes = [IsAuthenticated, IsSameSchool]

    def get(self, request):
        school   = request.school
        referrals = Referral.objects.filter(
            referrer=school, is_valid=True
        ).select_related('referred').order_by('-created_at')

        return Response({
            "referral_code":    school.referral_code,
            "referral_progress": school.referral_progress,
            "has_bonus":        school.has_referral_bonus,
            "is_early_adopter": school.is_early_adopter,
            "eligible_promo":   school.eligible_for_promo_annual,
            "referrals":        ReferralSerializer(referrals, many=True).data,
            "referred_by":      school.referred_by.name if school.referred_by else None,
            "instructions": (
                f"Partagez votre code {school.referral_code} à d'autres écoles. "
                f"Après 3 parrainages validés, vous débloquez l'annuel à 100 000 FCFA à vie !"
            ),
        })


class ApplyReferralView(APIView):
    """Appliquer un code de parrainage à l'école courante."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        s = ApplyReferralSerializer(data=request.data)
        if not s.is_valid():
            return Response(s.errors, status=400)

        success, message = Referral.apply_referral(
            referral_code=s.validated_data['referral_code'],
            new_school=request.school,
        )

        if not success:
            return Response({"error": message}, status=400)

        logger.info(f"[Referral] Parrainage appliqué : {request.school.name} | code: {s.validated_data['referral_code']}")
        return Response({
            "success":          True,
            "message":          message,
            "referral_progress": request.school.referred_by.referral_progress
                                 if request.school.referred_by else None,
        })


# ─────────────────────────────────────────────
# Grille tarifaire publique (page vitrine)
# ─────────────────────────────────────────────
class PublicPricingView(APIView):
    permission_classes = [AllowAny]
    throttle_scope     = 'public'

    def get(self, request):
        # Compter les early adopters restants
        early_adopters_left = max(0, 20 - School.objects.filter(is_early_adopter=True).count())

        return Response({
            "plans": [
                {
                    "id":          "monthly_classic",
                    "label":       "Mensuel Classique",
                    "price":       20_000,
                    "currency":    "FCFA",
                    "duration":    "30 jours",
                    "description": "Accès complet, sans engagement",
                    "highlight":   False,
                },
                {
                    "id":          "monthly_loyalty",
                    "label":       "Mensuel Fidélité",
                    "price":       15_000,
                    "currency":    "FCFA",
                    "duration":    "30 jours",
                    "description": "Prix réduit pour les écoles qui renouvellent dans les délais",
                    "highlight":   True,
                    "badge":       "-25%",
                },
                {
                    "id":          "annual_standard",
                    "label":       "Annuel Standard",
                    "price":       120_000,
                    "currency":    "FCFA",
                    "duration":    "365 jours",
                    "description": "12 mois d'accès — économisez 2 mois",
                    "highlight":   False,
                },
                {
                    "id":          "annual_promo",
                    "label":       "Annuel Promotionnel",
                    "price":       100_000,
                    "currency":    "FCFA",
                    "duration":    "365 jours",
                    "description": "Pour les 20 premières écoles ou les parrains actifs",
                    "highlight":   True,
                    "badge":       "PROMO",
                    "available":   early_adopters_left > 0,
                    "slots_left":  early_adopters_left,
                },
            ],
            "bonus_offert": {
                "title":       "2 mois offerts à l'inscription",
                "description": "Tout premier abonnement inclut 2 mois gratuits, quel que soit le plan choisi.",
                "applies_to":  "Tous les plans — une seule fois par école",
            },
            "referral": {
                "title":       "Programme de parrainage",
                "description": "Parrainez 3 écoles et débloquez l'annuel à 100 000 FCFA à vie.",
                "reward":      "Annuel 100 000 FCFA à vie (au lieu de 120 000 FCFA)",
            },
            "features": [
                "Gestion illimitée des élèves",
                "Traçabilité financière SHA-256 + RSA",
                "Reçus PDF signés avec QR code",
                "Bulletins de notes PDF",
                "Pointage des présences",
                "Import CSV/Excel des élèves",
                "Mode hors-ligne (PWA)",
                "Support WhatsApp",
            ],
        })
