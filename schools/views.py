"""
EduCore – Vues Schools, Subscription, Parrainage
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
    ReferralSerializer, SchoolRegisterSerializer,
)
from .services import provision_school_with_admin
from accounts.serializers import UserSerializer
from accounts.tokens import get_tokens_for_user, school_payload, serialize_affiliations

logger = logging.getLogger('educore')


# ─────────────────────────────────────────────
# Profil école
# ─────────────────────────────────────────────
class SchoolProfileView(APIView):
    """GET : tout utilisateur de l'école. PATCH : admin uniquement."""

    def get_permissions(self):
        if self.request.method == 'PATCH':
            return [IsAuthenticated(), IsSchoolAdmin()]
        return [IsAuthenticated(), IsSameSchool()]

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


class ValidateReferralView(APIView):
    """Vérifie un code de parrainage (inscription publique, AllowAny)."""
    permission_classes = [AllowAny]

    def get(self, request):
        code = (request.query_params.get('code') or '').strip().upper()
        if len(code) < 6:
            return Response({"valid": False, "error": "Code trop court"})

        school = School.objects.filter(referral_code__iexact=code).first()
        if not school:
            return Response({"valid": False, "error": "Code inconnu"})

        return Response({
            "valid": True,
            "referrer_name": school.name,
            "referral_code": school.referral_code,
        })


# ─────────────────────────────────────────────
# Grille tarifaire publique (page vitrine)
# ─────────────────────────────────────────────
class PublicPricingView(APIView):
    permission_classes = [AllowAny]

    # Display prices by market (billing remains XAF/FCFA).
    CURRENCY_PRICES = {
        "XAF": {
            "monthly_classic": 20_000,
            "monthly_loyalty": 15_000,
            "annual_standard": 120_000,
            "annual_promo": 100_000,
        },
        "XOF": {
            "monthly_classic": 20_000,
            "monthly_loyalty": 15_000,
            "annual_standard": 120_000,
            "annual_promo": 100_000,
        },
        "NGN": {
            "monthly_classic": 48_000,
            "monthly_loyalty": 36_000,
            "annual_standard": 290_000,
            "annual_promo": 242_000,
        },
        "GHS": {
            "monthly_classic": 410,
            "monthly_loyalty": 305,
            "annual_standard": 2_450,
            "annual_promo": 2_040,
        },
        "USD": {
            "monthly_classic": 30,
            "monthly_loyalty": 25,
            "annual_standard": 200,
            "annual_promo": 165,
        },
    }

    def get(self, request):
        # Compter les early adopters restants
        early_adopters_left = max(0, 20 - School.objects.filter(is_early_adopter=True).count())
        currency = (request.query_params.get("currency") or "XAF").upper()
        prices = self.CURRENCY_PRICES.get(currency) or self.CURRENCY_PRICES["XAF"]
        unit = "FCFA" if currency in ("XAF", "XOF") else currency

        return Response({
            "currency": currency,
            "currencies": [
                {"code": "XAF", "label": "CFA Afrique centrale"},
                {"code": "XOF", "label": "CFA Afrique de l'Ouest"},
                {"code": "NGN", "label": "Naira (Nigeria)"},
                {"code": "GHS", "label": "Cedi (Ghana)"},
                {"code": "USD", "label": "US Dollar"},
            ],
            "prices_by_currency": self.CURRENCY_PRICES,
            "early_adopter_slots_left": early_adopters_left,
            "early_adopter_slots_total": 20,
            "plans": [
                {
                    "id":          "monthly_classic",
                    "label":       "Mensuel Classique",
                    "price":       prices["monthly_classic"],
                    "currency":    unit,
                    "duration":    "30 jours",
                    "description": "Accès complet, sans engagement",
                    "highlight":   False,
                },
                {
                    "id":          "monthly_loyalty",
                    "label":       "Mensuel Fidélité",
                    "price":       prices["monthly_loyalty"],
                    "currency":    unit,
                    "duration":    "30 jours",
                    "description": "Prix réduit pour les écoles qui renouvellent dans les délais",
                    "highlight":   True,
                    "badge":       "-25%",
                },
                {
                    "id":          "annual_standard",
                    "label":       "Annuel Standard",
                    "price":       prices["annual_standard"],
                    "currency":    unit,
                    "duration":    "365 jours",
                    "description": "12 mois d'accès — économisez 2 mois",
                    "highlight":   False,
                },
                {
                    "id":          "annual_promo",
                    "label":       "Annuel Promotionnel",
                    "price":       prices["annual_promo"],
                    "currency":    unit,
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
                "Import Excel des élèves",
                "Mode hors-ligne (PWA)",
                "Support WhatsApp",
            ],
        })


# ─────────────────────────────────────────────
# Inscription publique (créateur = admin école)
# ─────────────────────────────────────────────
class SchoolRegisterView(APIView):
    """
    Crée l'école et le compte du responsable en tant qu'admin (UserSchool.role=admin).
    L'abonnement reste inactif jusqu'à activation manuelle (paiement WhatsApp).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SchoolRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data = serializer.validated_data
        try:
            result = provision_school_with_admin(
                school_name=data['school_name'],
                contact_name=data.get('contact_name', ''),
                email=data.get('email', ''),
                phone=data.get('phone', ''),
                city=data.get('city', ''),
                country=data.get('country', ''),
                plan=data.get('plan', 'monthly_classic'),
                referral_code=data.get('referral_code', ''),
                username=data.get('username') or None,
                password=data['password'],
                activate_subscription=False,
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)

        school = result['school']
        user = result['user']
        membership = result['membership']
        tokens = get_tokens_for_user(user, school=school, role=membership.role)

        logger.info(
            "[Register] Inscription publique : %s → admin %s",
            school.name, user.username,
        )

        return Response({
            "success": True,
            "message": (
                "École créée. Vous êtes administrateur. "
                "Finalisez le paiement pour activer l'abonnement."
            ),
            "tokens": tokens,
            "user": UserSerializer(user).data,
            "affiliations": serialize_affiliations(user),
            "active_school": school_payload(school),
            "active_role": membership.role,
            "school": school_payload(school),
            "subscription_active": False,
        }, status=201)
