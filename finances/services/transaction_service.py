"""
Gescole – Service de traçabilité financière COMPLET
SHA-256 + RSA-2048 avec PSS padding
Étape 5 — Version production
"""
import hashlib
import json
import logging
from datetime import datetime, timezone

from django.conf import settings
from django.db import transaction as db_transaction

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.exceptions import InvalidSignature

logger = logging.getLogger('gescole')


class SignatureUnavailable(RuntimeError):
    """Les clés RSA sont absentes ou inutilisables : la transaction ne peut pas être signée."""


def _unsigned_allowed() -> bool:
    """
    Autorise les signatures provisoires (développement sans clés RSA).
    Par défaut : uniquement quand DEBUG est actif.
    """
    return bool(getattr(settings, 'GESCOLE_ALLOW_UNSIGNED_TRANSACTIONS', settings.DEBUG))


class TransactionService:

    # ─────────────────────────────────────────────
    # CRÉATION — point d'entrée principal
    # ─────────────────────────────────────────────
    @staticmethod
    @db_transaction.atomic
    def create(school, student, fee_type, amount,
               payment_method, recorded_by, notes='', offline_uuid=None):
        """
        Crée une transaction signée et l'ajoute à la chaîne de hash.
        Utilise SELECT FOR UPDATE pour éviter les race conditions.
        """
        from finances.models import Transaction
        from finances.utils import generate_receipt_number

        # Verrouiller la dernière transaction de l'école
        last_tx = (
            Transaction.objects
            .for_school(school)
            .select_for_update()
            .order_by('-created_at')
            .first()
        )

        previous_hash  = last_tx.hash if last_tx else 'GENESIS'
        receipt_number = generate_receipt_number(school)
        now            = datetime.now(timezone.utc)

        # ── 1. Construire le payload ───────────────
        payload = {
            "school_id":      school.id,
            "receipt_number": receipt_number,
            "student_id":     student.id,
            "student_name":   student.nom_complet,
            "fee_type":       fee_type.name,
            "amount":         str(amount),
            "payment_method": payment_method,
            "recorded_by":    recorded_by.id,
            "timestamp":      now.isoformat(),
            "previous_hash":  previous_hash,
        }
        payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False)

        # ── 2. Hash SHA-256 ───────────────────────
        tx_hash = hashlib.sha256(payload_json.encode('utf-8')).hexdigest()

        # ── 3. Signature RSA ──────────────────────
        signature = TransactionService._sign(tx_hash)

        # ── 4. Enregistrement (append-only) ───────
        tx = Transaction.objects.create(
            school          = school,
            receipt_number  = receipt_number,
            student         = student,
            fee_type        = fee_type,
            amount          = amount,
            payment_method  = payment_method,
            recorded_by     = recorded_by,
            notes           = notes,
            academic_year   = school.current_year,
            status          = 'confirmed',
            offline_uuid    = offline_uuid,
            previous_hash   = previous_hash,
            payload_json    = payload_json,
            hash            = tx_hash,
            signature       = signature,
            signed_at       = now,
        )

        logger.info(
            f"[Tracabilite] TX créée : {tx.receipt_number} | "
            f"hash={tx_hash[:16]}... | école={school.name}"
        )
        return tx


    # ─────────────────────────────────────────────
    # ANNULATION — transaction corrective
    # ─────────────────────────────────────────────
    @staticmethod
    @db_transaction.atomic
    def cancel(original_tx, cancelled_by, reason=''):
        """
        Annule une transaction en créant une transaction corrective
        avec un montant négatif. Ne supprime JAMAIS l'originale.
        """
        if original_tx.status == 'cancelled':
            raise ValueError("Cette transaction est déjà annulée.")

        corrective = TransactionService.create(
            school         = original_tx.school,
            student        = original_tx.student,
            fee_type       = original_tx.fee_type,
            amount         = -original_tx.amount,
            payment_method = original_tx.payment_method,
            recorded_by    = cancelled_by,
            notes          = f"ANNULATION #{original_tx.receipt_number}. Motif: {reason}",
        )

        original_tx.status          = 'cancelled'
        original_tx.cancelled_by_tx = corrective
        original_tx.save(update_fields=['status', 'cancelled_by_tx'])

        logger.info(f"[Tracabilite] TX annulée : {original_tx.receipt_number} → corrective : {corrective.receipt_number}")
        return corrective


    # ─────────────────────────────────────────────
    # VÉRIFICATION — reçu unique (QR code)
    # ─────────────────────────────────────────────
    @staticmethod
    def verify_single(uuid):
        """
        Vérifie l'authenticité d'un reçu via son UUID.
        Accessible publiquement sans authentification.
        """
        from finances.models import Transaction
        try:
            tx = Transaction.objects.select_related(
                'student', 'fee_type', 'school'
            ).get(uuid=uuid)
        except Transaction.DoesNotExist:
            return {"valid": False, "error": "Reçu introuvable."}

        # Recalculer le hash
        recalculated = hashlib.sha256(tx.payload_json.encode('utf-8')).hexdigest()
        hash_ok      = recalculated == tx.hash

        # Vérifier la signature RSA
        sig_ok = TransactionService._verify_signature(tx.hash, tx.signature)

        return {
            "valid":           hash_ok and sig_ok,
            "receipt_number":  tx.receipt_number,
            "student":         tx.student.nom_complet,
            "student_matricule": tx.student.matricule,
            "amount":          str(tx.amount),
            "fee_type":        tx.fee_type.name,
            "school":          tx.school.name,
            "payment_method":  tx.get_payment_method_display(),
            "academic_year":   tx.academic_year,
            "date":            tx.signed_at.isoformat() if tx.signed_at else None,
            "status":          tx.status,
            "hash_valid":      hash_ok,
            "signature_valid": sig_ok,
        }


    # ─────────────────────────────────────────────
    # VÉRIFICATION — chaîne complète
    # ─────────────────────────────────────────────
    @staticmethod
    def verify_chain(school):
        """
        Rejoue toute la chaîne de transactions d'une école
        et retourne un rapport d'intégrité complet.
        """
        from finances.models import Transaction
        transactions  = Transaction.objects.for_school(school).order_by('created_at')
        errors        = []
        previous_hash = 'GENESIS'
        checked       = 0

        for tx in transactions:
            checked += 1

            # Vérifier le chaînage
            if tx.previous_hash != previous_hash:
                errors.append({
                    "receipt":           tx.receipt_number,
                    "error":             "Rupture de chaîne détectée",
                    "expected_previous": previous_hash,
                    "found_previous":    tx.previous_hash,
                })

            # Recalculer le hash
            recalculated = hashlib.sha256(tx.payload_json.encode('utf-8')).hexdigest()
            if recalculated != tx.hash:
                errors.append({
                    "receipt": tx.receipt_number,
                    "error":   "Hash invalide — données modifiées en base",
                })

            # Vérifier la signature RSA
            if not TransactionService._verify_signature(tx.hash, tx.signature):
                errors.append({
                    "receipt": tx.receipt_number,
                    "error":   "Signature RSA invalide",
                })

            previous_hash = tx.hash

        return {
            "school":   school.name,
            "checked":  checked,
            "valid":    len(errors) == 0,
            "errors":   errors,
            "message":  "Chaîne intègre ✓" if not errors else f"{len(errors)} anomalie(s) détectée(s)",
        }


    # ─────────────────────────────────────────────
    # CRYPTOGRAPHIE — méthodes privées
    # ─────────────────────────────────────────────

    @staticmethod
    def _load_private_key():
        """Charge la clé privée RSA depuis le chemin configuré."""
        path = getattr(settings, 'GESCOLE_PRIVATE_KEY_PATH', '/etc/gescole/private_key.pem')
        with open(path, 'rb') as f:
            return serialization.load_pem_private_key(f.read(), password=None)

    @staticmethod
    def _load_public_key():
        """Charge la clé publique RSA depuis le chemin configuré."""
        path = getattr(settings, 'GESCOLE_PUBLIC_KEY_PATH', '/etc/gescole/public_key.pem')
        with open(path, 'rb') as f:
            return serialization.load_pem_public_key(f.read())

    @staticmethod
    def _sign(tx_hash: str) -> str:
        """Signe le hash SHA-256 avec la clé privée RSA. Retourne la signature en hex."""
        try:
            private_key = TransactionService._load_private_key()
            signature   = private_key.sign(
                tx_hash.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return signature.hex()
        except FileNotFoundError as e:
            if not _unsigned_allowed():
                raise SignatureUnavailable(
                    "Clé privée RSA introuvable — impossible de signer la transaction."
                ) from e
            # Clé privée absente → mode dégradé (dev sans clés)
            logger.warning("[Tracabilite] Clé privée introuvable — signature provisoire activée")
            return f"NO_KEY:{tx_hash[:32]}"
        except Exception as e:
            logger.exception("[Tracabilite] Erreur signature RSA")
            if not _unsigned_allowed():
                raise SignatureUnavailable(
                    f"Signature RSA impossible : {e}"
                ) from e
            return f"ERROR:{tx_hash[:32]}"

    @staticmethod
    def _verify_signature(tx_hash: str, signature_hex: str) -> bool:
        """Vérifie la signature RSA d'un hash. Retourne True si valide."""
        # Signature provisoire (sans clés) : acceptée en dev uniquement
        if signature_hex.startswith(('NO_KEY:', 'ERROR:', 'PROVISIONAL:')):
            if _unsigned_allowed():
                logger.warning("[Tracabilite] Signature provisoire détectée — vérification ignorée (mode dégradé)")
                return True
            logger.error("[Tracabilite] Signature provisoire rejetée — clés RSA requises")
            return False

        try:
            public_key = TransactionService._load_public_key()
            public_key.verify(
                bytes.fromhex(signature_hex),
                tx_hash.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
        except InvalidSignature:
            logger.warning("[Tracabilite] Signature RSA invalide")
            return False
        except FileNotFoundError:
            logger.error("[Tracabilite] Clé publique RSA introuvable — vérification impossible")
            return False
        except Exception:
            logger.exception("[Tracabilite] Erreur vérification RSA")
            return False
