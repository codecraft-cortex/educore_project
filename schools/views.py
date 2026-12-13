"""
EduCore – Vues Schools, Subscription, Parrainage, NotchPay
"""
import json
import logging

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView

from core.permissions import IsSchoolAdmin, IsSameSchool
from .models import School, Referral
from .notchpay import NotchPayError, verify_webhook_signature
from .payments import (
    create_renewal_checkout,
    create_signup_checkout,
    handle_webhook_event,
    process_pending_payment,
    verify_local_payment,
)
from .pricing import public_pricing_payload
from .serializers import (
    ApplyReferralSerializer,
    ReferralSerializer,
    SchoolRegisterSerializer,
    SchoolSerializer,
    SubscriptionCheckoutSerializer,
    SubscriptionSerializer,
)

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
        return Response(
            SchoolSerializer(request.school, context={'request': request}).data,
        )

    def patch(self, request):
        # JSON ou multipart (upload logo)
        data = request.data.copy() if hasattr(request.data, 'copy') else request.data
        s = SchoolSerializer(
            request.school,
            data=data,
            partial=True,
            context={'request': request},
        )
        if not s.is_valid():
            return Response(s.errors, status=400)
        s.validated_data.pop('subdomain', None)
        try:
            s.save()
        except DRFValidationError:
            # ValidationError du serializer : déjà un 400 propre avec clés de
            # champs exploitable côté UI (ex. {'logo': ['Extension ...']}).
            raise
        except Exception as exc:
            # Upload logo ou autre : toujours une réponse JSON exploitable
            # (jamais le dump 500 qui masque la vraie cause côté UI).
            logger.exception("PATCH /schools/profile a échoué : %s", exc)
            return Response(
                {'error': (
                    "L'enregistrement a échoué. Réessayez ; si le problème "
                    "persiste, utilisez une image JPG/PNG de moins de 10 Mo."
                )},
                status=400,
            )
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
        return Response({
            "error": (
                "Le renouvellement direct n'est plus accepté. "
                "Utilisez POST /api/schools/subscription/checkout/ (NotchPay)."
            ),
            "checkout": "/api/schools/subscription/checkout/",
        }, status=400)


class SubscriptionCheckoutView(APIView):
    """Initie un paiement NotchPay pour renouveler l'abonnement."""

    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        serializer = SubscriptionCheckoutSerializer(
            data=request.data, context={'request': request},
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        data = serializer.validated_data
        try:
            result = create_renewal_checkout(
                school=request.school,
                plan=data['plan'],
                duration_months=data.get('duration_months', 1),
                currency=data.get('currency', 'XAF'),
                idempotency_key=data.get('idempotency_key'),
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)
        except NotchPayError as e:
            return Response({"error": str(e)}, status=502)

        if result.get('already_complete'):
            # Retry après succès : le paiement est déjà appliqué, pas de
            # nouvelle intention — l'école n'est jamais débitée deux fois.
            return Response({
                "success": True,
                "already_complete": True,
                "status": "complete",
                "reference": result['reference'],
                "message": "Ce paiement a déjà été complété : votre abonnement est actif.",
            }, status=200)

        return Response({
            "success": True,
            "authorization_url": result['authorization_url'],
            "reference": result['reference'],
            "amount": result['amount'],
            "currency": result['currency'],
            "plan": result['plan'],
            "duration_months": result.get('duration_months'),
            # True = intention de paiement existante reprise (retry réseau)
            "resumed": bool(result.get('resumed')),
        }, status=201)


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
                f"Après 3 parrainages validés, vous débloquez un avantage exclusif !"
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


class ClaimReferralBonusView(APIView):
    """Active le bonus parrainage lorsque 3 écoles ont été parrainées."""
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        ok, message = request.school.claim_referral_bonus()
        if not ok:
            return Response({"error": message}, status=400)
        request.school.refresh_from_db()
        logger.info(
            "[Referral] Bonus claimé par %s (%s)",
            request.school.name,
            request.user.username,
        )
        return Response({
            "success": True,
            "message": message,
            "has_bonus": request.school.has_referral_bonus,
            "eligible_promo": request.school.eligible_for_promo_annual,
            "referral_progress": request.school.referral_progress,
        })


class ValidateReferralView(APIView):
    """Vérifie un code de parrainage (inscription publique, AllowAny)."""
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'referral'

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

    def get(self, request):
        return Response(public_pricing_payload())


# ─────────────────────────────────────────────
# Inscription publique → checkout NotchPay
# ─────────────────────────────────────────────
class SchoolRegisterView(APIView):
    """
    Valide l'inscription, crée un PendingRegistration et renvoie
    l'URL Collect NotchPay. L'école est créée au webhook payment.complete.
    """
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'register'

    def post(self, request):
        serializer = SchoolRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        try:
            result = create_signup_checkout(serializer.validated_data)
        except ValueError as e:
            return Response({"error": str(e)}, status=400)
        except NotchPayError as e:
            return Response({"error": str(e)}, status=502)

        logger.info(
            "[Register] Checkout NotchPay | %s | ref=%s | %s %s",
            serializer.validated_data.get('school_name'),
            result['reference'],
            result['amount'],
            result['currency'],
        )

        return Response({
            "success": True,
            "message": "Paiement initialisé. Choisissez votre opérateur Mobile Money.",
            "authorization_url": result.get('authorization_url') or '',
            "reference": result['reference'],
            "amount": result['amount'],
            "currency": result['currency'],
            "plan": result['plan'],
            "duration_months": result.get('duration_months'),
        }, status=201)


@method_decorator(csrf_exempt, name='dispatch')
class NotchPayProcessView(APIView):
    """
    Direct Charge — envoie le prompt Mobile Money (reste sur EduCore).
    Body: { reference, channel: cm.mtn|cm.orange, phone }
    """
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'register'

    def post(self, request):
        reference = (request.data.get('reference') or '').strip()
        channel = (request.data.get('channel') or '').strip()
        phone = (request.data.get('phone') or '').strip()
        try:
            result = process_pending_payment(
                reference=reference, channel=channel, phone=phone,
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=400)
        except NotchPayError as e:
            return Response({"error": str(e)}, status=502)

        return Response(result, status=202)


@method_decorator(csrf_exempt, name='dispatch')
class NotchPayWebhookView(APIView):
    """Webhook NotchPay — vérifie la signature HMAC puis applique le paiement."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'webhook'

    def post(self, request):
        raw = request.body
        signature = (
            request.headers.get('x-notch-signature')
            or request.META.get('HTTP_X_NOTCH_SIGNATURE')
            or ''
        )
        if not verify_webhook_signature(raw, signature):
            logger.warning('[NotchPay] Signature webhook invalide')
            return Response({"error": "Invalid signature"}, status=403)

        try:
            event = json.loads(raw.decode('utf-8') or '{}')
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Response({"error": "Invalid JSON"}, status=400)

        try:
            result = handle_webhook_event(event)
        except ValueError as e:
            logger.exception('[NotchPay] Webhook processing error')
            return Response({"error": str(e)}, status=400)
        except Exception:
            logger.exception('[NotchPay] Webhook unexpected error')
            return Response({"error": "Processing failed"}, status=500)

        return Response({"received": True, **result}, status=200)


class NotchPayVerifyView(APIView):
    """Vérifie le statut d'un paiement (callback SPA)."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle, AnonRateThrottle]
    throttle_scope = 'public_verify'

    def get(self, request):
        reference = (
            request.query_params.get('reference')
            or request.query_params.get('trxref')
            or ''
        ).strip()
        if not reference:
            return Response({"error": "reference requis"}, status=400)

        data = verify_local_payment(reference)
        if data is None:
            return Response({"error": "Paiement introuvable"}, status=404)

        return Response(data)
