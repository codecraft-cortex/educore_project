"""
EduCore – Client HTTP Notch Pay (Collect) + vérification webhooks.
"""
import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger('educore')


class NotchPayError(Exception):
    def __init__(self, message, status_code=None, payload=None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload or {}


def _public_key():
    return (getattr(settings, 'NOTCHPAY_PUBLIC_KEY', '') or '').strip()


def _hash_key():
    return (getattr(settings, 'NOTCHPAY_HASH_KEY', '') or '').strip()


def _base_url():
    return (
        getattr(settings, 'NOTCHPAY_BASE_URL', '') or 'https://api.notchpay.co'
    ).rstrip('/')


def is_configured():
    return bool(_public_key())


def verify_webhook_signature(raw_body, signature):
    """HMAC-SHA256 du corps brut avec NOTCHPAY_HASH_KEY."""
    hash_key = _hash_key()
    if not hash_key or not signature:
        return False
    if isinstance(raw_body, bytes):
        payload = raw_body
    else:
        payload = (raw_body or '').encode('utf-8')
    expected = hmac.new(
        hash_key.encode('utf-8'),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def _friendly_network_error(exc):
    reason = str(getattr(exc, 'reason', '') or exc)
    low = reason.lower()
    if 'name resolution' in low or 'nodename' in low or 'errno -3' in low:
        return (
            'Impossible de joindre NotchPay (DNS). '
            'Vérifiez votre connexion internet, puis réessayez.'
        )
    if 'timed out' in low or 'timeout' in low:
        return 'Délai dépassé en contactant NotchPay. Réessayez dans un instant.'
    return f'Erreur réseau NotchPay : {exc}'


def _is_transient_dns(exc):
    reason = str(getattr(exc, 'reason', '') or exc).lower()
    return 'name resolution' in reason or 'errno -3' in reason


def _request(method, path, body=None, *, retries=2):
    url = f'{_base_url()}{path}'
    data = None
    headers = {
        'Authorization': _public_key(),
        'Accept': 'application/json',
    }
    if body is not None:
        data = json.dumps(body).encode('utf-8')
        headers['Content-Type'] = 'application/json'

    last_url_error = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode('utf-8')
                status = resp.status
            break
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode('utf-8', errors='replace')
            status = exc.code
            try:
                payload = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                payload = {}
            msg = payload.get('message') or f'NotchPay HTTP {status}'
            raise NotchPayError(msg, status_code=status, payload=payload) from exc
        except urllib.error.URLError as exc:
            last_url_error = exc
            if attempt < retries and _is_transient_dns(exc):
                logger.warning(
                    '[NotchPay] DNS transient (attempt %s/%s): %s',
                    attempt + 1, retries + 1, exc,
                )
                continue
            logger.exception('[NotchPay] network error: %s', exc)
            raise NotchPayError(_friendly_network_error(exc)) from exc
    else:
        raise NotchPayError(_friendly_network_error(last_url_error)) from last_url_error

    try:
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        payload = {}

    # NotchPay Direct Charge renvoie souvent 202 Accepted
    if status < 200 or status >= 300:
        msg = payload.get('message') or f'NotchPay HTTP {status}'
        raise NotchPayError(msg, status_code=status, payload=payload)

    return payload


def initialize_payment(
    *,
    amount,
    currency,
    email=None,
    phone=None,
    customer=None,
    description='',
    reference='',
    callback='',
):
    if not is_configured():
        raise NotchPayError('NotchPay non configuré (NOTCHPAY_PUBLIC_KEY manquant).')

    body = {
        'amount': int(amount),
        'currency': currency,
        'description': description or 'Abonnement EduCore',
    }
    if reference:
        body['reference'] = reference
    if callback:
        body['callback'] = callback
    if customer:
        body['customer'] = customer
    elif email:
        body['email'] = email
    elif phone:
        body['phone'] = phone
    else:
        raise NotchPayError('email, phone ou customer requis pour NotchPay.')

    return _request('POST', '/payments', body)


def retrieve_payment(reference):
    if not is_configured():
        raise NotchPayError('NotchPay non configuré (NOTCHPAY_PUBLIC_KEY manquant).')
    return _request('GET', f'/payments/{reference}')


def process_payment(*, reference, channel, phone=''):
    """
    Direct Charge : déclenche le prompt Mobile Money (MTN / Orange)
    sans passer par la page Collect hébergée.
    """
    if not is_configured():
        raise NotchPayError('NotchPay non configuré (NOTCHPAY_PUBLIC_KEY manquant).')
    ref = (reference or '').strip()
    if not ref:
        raise NotchPayError('Référence de paiement manquante.')
    ch = (channel or '').strip().lower()
    if not ch:
        raise NotchPayError('Canal de paiement manquant.')

    body = {'channel': ch, 'data': {}}
    number = _normalize_cm_momo_phone(phone)
    if number:
        body['data']['phone'] = number
        body['data']['account_number'] = number

    # NotchPay accepte PUT ou POST sur /payments/{reference}
    return _request('PUT', f'/payments/{ref}', body)


def _normalize_cm_momo_phone(phone):
    """NotchPay attend des chiffres (ex. 237698070143), sans '+'."""
    digits = ''.join(c for c in str(phone or '') if c.isdigit())
    if not digits:
        return ''
    if digits.startswith('00'):
        digits = digits[2:]
    # National 9 chiffres → préfixe Cameroun
    if len(digits) == 9 and digits[0] in '6789':
        digits = f'237{digits}'
    elif len(digits) == 10 and digits.startswith('0'):
        digits = f'237{digits[1:]}'
    return digits
