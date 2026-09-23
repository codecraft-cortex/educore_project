"""
EduCore – SubscriptionMiddleware
Politique tarifaire unique Premium :
- Actif : accès normal
- Période de grâce (7j) : accès avec avertissement
- Expiré : accès bloqué
"""
import logging
from django.utils import timezone
from django.http import JsonResponse
from django.conf import settings

logger = logging.getLogger('educore')

PUBLIC_PATHS = frozenset([
    '/api/auth/login/',
    '/api/auth/platform-login/',
    '/api/auth/refresh/',
    '/api/auth/select-school/',
    '/api/auth/switch-school/',
    '/api/auth/password-reset/',
    '/api/health/',
    '/api/verify/',
    '/api/schools/pricing/',
    '/api/schools/referral/validate/',
    '/api/schools/register/',
    # Toujours consultable pour afficher le statut / CTA renouvellement
    '/api/schools/subscription/',
    '/api/schools/subscription/renew/',
    '/api/schools/subscription/checkout/',
    '/api/payments/notchpay/webhook/',
    '/api/payments/notchpay/verify/',
    '/api/payments/notchpay/process/',
    '/admin/',
])


class SubscriptionMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(request, 'school_inactive', False) and not self._is_public_path(request.path):
            return JsonResponse({
                "error":  "Cette école a été désactivée. Contactez EduCore.",
                "code":   "SCHOOL_DEACTIVATED",
            }, status=403)

        school = getattr(request, 'school', None)

        if school is None:
            return self.get_response(request)

        if self._is_public_path(request.path):
            return self.get_response(request)

        sub = getattr(school, 'subscription', None)

        if sub is None:
            return JsonResponse({
                "error":   "Aucun abonnement actif trouvé.",
                "code":    "NO_SUBSCRIPTION",
                "school":  school.name,
                "pricing": {
                    "first_price": 20000,
                    "message":    "Contactez EduCore pour souscrire — 20 000 FCFA/mois",
                },
            }, status=403)

        # ── Complètement expiré (grâce épuisée) ──
        if sub.is_expired:
            info = sub.get_renewal_info()
            return JsonResponse({
                "error":        "Abonnement expiré. Veuillez renouveler.",
                "code":         "SUBSCRIPTION_EXPIRED",
                "expired_at":   sub.end_date.isoformat(),
                "renewal_info": info,
            }, status=403)

        # ── Période de grâce ──────────────────────
        if sub.is_in_grace_period:
            info = sub.get_renewal_info()
            renewal_price = info['available_plans']['classic_1']['price']
            request.subscription_warning = {
                "code":             "GRACE_PERIOD",
                "grace_days_left":  sub.grace_days_remaining,
                "renewal_price":    renewal_price,
                "message": (
                    f"Votre abonnement a expiré. "
                    f"Renouvelez dans les {sub.grace_days_remaining} jour(s) "
                    f"(à partir de {renewal_price:,} FCFA)."
                    .replace(',', ' ')
                ),
            }

        return self.get_response(request)

    def _is_public_path(self, path):
        return any(path.startswith(p) for p in PUBLIC_PATHS)
