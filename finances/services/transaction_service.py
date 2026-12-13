"""
EduCore – Service de traçabilité financière
SHA-256 + RSA-2048 (PSS)

Formule canonique :
  hash_n = SHA256(
      previous_hash_n
    + id_transaction_n
    + student_id
    + montant
    + timestamp
    + recu_numero
  )
Puis hash_n est signé avec la clé privée RSA → champ signature.

Chaîne globale par école (tous élèves) :
  previous_hash_n = hash de la TX précédente de l'école, ou « GENESIS »

Vérification auditeur : clé publique + rejeu de toute la chaîne.

Annulation : nouvelle TX tx_type=reversal (montant négatif) qui référence
l'opération via reverses_tx — jamais de DELETE.
"""
import hashlib
import logging
import uuid as uuid_lib
from datetime import datetime, timezone
from decimal import Decimal

from django.conf import settings
from django.db import transaction as db_transaction

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from schools.academic_year import resolve_current_year

logger = logging.getLogger('educore')


class TransactionService:

    ALGORITHM = 'sha256_chain_v2'
    FORMULA = (
        "hash_n = SHA256(previous_hash + id + student_id + montant + timestamp + recu_numero)"
    )

    # ─────────────────────────────────────────────
    # FORMULE DE HASH
    # ─────────────────────────────────────────────
    @staticmethod
    def format_amount(amount) -> str:
        """Montant canonique à 2 décimales (ex. 50000.00)."""
        return f"{Decimal(amount):.2f}"

    @staticmethod
    def format_timestamp(dt: datetime) -> str:
        """Timestamp UTC ISO-8601 (secondes) stable pour le hash."""
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        # Truncature µs : évite les écarts SQLite / PostgreSQL au rejeu
        dt = dt.replace(microsecond=0)
        return dt.isoformat()

    @staticmethod
    def build_hash_input(
        *,
        previous_hash,
        transaction_id,
        student_id,
        amount,
        timestamp,
        receipt_number,
    ) -> str:
        """
        Chaîne exacte hachée :
        previous_hash + id_transaction + student_id + montant + timestamp + recu_numero
        """
        return (
            f"{previous_hash}"
            f"{transaction_id}"
            f"{student_id}"
            f"{TransactionService.format_amount(amount)}"
            f"{timestamp}"
            f"{receipt_number}"
        )

    @staticmethod
    def hash_input_from_tx(tx) -> str:
        """Reconstruit l'entrée de hash à partir des colonnes (rejeu auditeur)."""
        ts = TransactionService.format_timestamp(tx.signed_at) if tx.signed_at else ''
        return TransactionService.build_hash_input(
            previous_hash=tx.previous_hash,
            transaction_id=tx.id,
            student_id=tx.student_id,
            amount=tx.amount,
            timestamp=ts,
            receipt_number=tx.receipt_number,
        )

    @staticmethod
    def compute_hash(hash_input: str) -> str:
        return hashlib.sha256(hash_input.encode('utf-8')).hexdigest()

    @staticmethod
    def recalculate_hash(tx) -> str:
        """Recalcule le hash via la formule concat (colonnes métier)."""
        return TransactionService.compute_hash(TransactionService.hash_input_from_tx(tx))

    # ─────────────────────────────────────────────
    # CRÉATION — point d'entrée principal
    # ─────────────────────────────────────────────
    @staticmethod
    @db_transaction.atomic
    def create(
        school,
        student,
        fee_type,
        amount,
        payment_method,
        recorded_by,
        notes='',
        offline_uuid=None,
        *,
        tx_type=None,
        reverses_tx=None,
    ):
        """
        Crée une transaction signée et l'ajoute à la chaîne globale de l'école.
        1) Insert (obtient id)  2) hash_n = SHA256(…)  3) signature RSA  4) finalize
        previous_hash = hash de la dernière TX de l'école (tous élèves).
        """
        from schools.models import School
        from finances.models import Transaction
        from finances.utils import generate_receipt_number

        if tx_type is None:
            tx_type = Transaction.TX_TYPE_PAYMENT

        if tx_type == Transaction.TX_TYPE_REVERSAL and reverses_tx is None:
            raise ValueError("Une TX REVERSAL doit référencer reverses_tx.")
        if tx_type == Transaction.TX_TYPE_PAYMENT and reverses_tx is not None:
            raise ValueError("Une TX payment ne peut pas avoir reverses_tx.")

        school = School.objects.select_for_update().get(pk=school.pk)

        # Chaîne globale : dernière TX de l'école, quel que soit l'élève
        last_tx = (
            Transaction.objects
            .for_school(school)
            .select_for_update()
            .order_by('-created_at')
            .first()
        )

        previous_hash = last_tx.hash if last_tx else 'GENESIS'
        receipt_number = generate_receipt_number(school)
        now = datetime.now(timezone.utc).replace(microsecond=0)
        timestamp_str = TransactionService.format_timestamp(now)

        # Placeholder unique (contrainte unique sur hash) avant finalisation
        pending_hash = hashlib.sha256(
            f"pending:{uuid_lib.uuid4()}".encode('utf-8')
        ).hexdigest()

        tx = Transaction.objects.create(
            school=school,
            receipt_number=receipt_number,
            tx_type=tx_type,
            reverses_tx=reverses_tx,
            student=student,
            fee_type=fee_type,
            amount=amount,
            payment_method=payment_method,
            recorded_by=recorded_by,
            notes=notes,
            academic_year=resolve_current_year(school),
            status='pending',
            offline_uuid=offline_uuid,
            previous_hash=previous_hash,
            payload_json='',
            hash=pending_hash,
            signature='',
            signed_at=now,
        )

        hash_input = TransactionService.build_hash_input(
            previous_hash=previous_hash,
            transaction_id=tx.id,
            student_id=student.id,
            amount=amount,
            timestamp=timestamp_str,
            receipt_number=receipt_number,
        )
        tx_hash = TransactionService.compute_hash(hash_input)
        signature = TransactionService._sign(tx_hash)

        # Finalisation hors save() append-only (status encore pending → champs crypto)
        Transaction.unrestricted.filter(pk=tx.pk).update(
            payload_json=hash_input,
            hash=tx_hash,
            signature=signature,
            signed_at=now,
            status='confirmed',
        )
        tx.refresh_from_db()

        # Écriture ledger auto (hors reversals négatifs gérés à l'annulation)
        if tx_type == Transaction.TX_TYPE_PAYMENT:
            try:
                from accounting.models import LedgerEntry
                from django.utils import timezone as dj_tz
                LedgerEntry.objects.create(
                    school=school,
                    scope=LedgerEntry.SCOPE_SCHOOL,
                    kind=LedgerEntry.KIND_INCOME,
                    label=f"Paiement {tx.receipt_number}",
                    category='fees',
                    amount=abs(Decimal(str(amount))),
                    entry_date=dj_tz.localdate(),
                    notes=notes or '',
                    created_by=recorded_by,
                    source_type='transaction',
                    source_id=str(tx.id),
                )
            except Exception:
                logger.exception('[Accounting] ledger auto create failed tx=%s', tx.id)

        try:
            from core.audit import log_audit
            log_audit(
                action='payment_create',
                actor=recorded_by,
                school=school,
                entity_type='transaction',
                entity_id=tx.id,
                summary=f'Payment {tx.receipt_number}',
                diff={'amount': str(amount), 'fee_type_id': getattr(fee_type, 'id', None)},
            )
        except Exception:
            pass

        try:
            from dashboard.cache_keys import bump_school_dashboards
            bump_school_dashboards(school.id)
        except Exception:
            pass

        logger.info(
            f"[Tracabilite] TX créée : {tx.receipt_number} | "
            f"type={tx_type} | id={tx.id} | hash={tx_hash[:16]}... | école={school.name}"
        )
        return tx

    # ─────────────────────────────────────────────
    # ANNULATION — TX REVERSAL (jamais de DELETE)
    # ─────────────────────────────────────────────
    @staticmethod
    @db_transaction.atomic
    def cancel(original_tx, cancelled_by, reason=''):
        """
        Annule en créant une TX de type REVERSAL qui référence l'originale.
        L'originale reste en base (status=cancelled) — jamais de suppression.
        """
        from finances.models import Transaction

        if original_tx.status == 'cancelled':
            raise ValueError("Cette transaction est déjà annulée.")
        if original_tx.tx_type == Transaction.TX_TYPE_REVERSAL:
            raise ValueError("On ne peut pas annuler une transaction REVERSAL.")

        corrective = TransactionService.create(
            school=original_tx.school,
            student=original_tx.student,
            fee_type=original_tx.fee_type,
            amount=-original_tx.amount,
            payment_method=original_tx.payment_method,
            recorded_by=cancelled_by,
            notes=f"REVERSAL #{original_tx.receipt_number}. Motif: {reason}",
            tx_type=Transaction.TX_TYPE_REVERSAL,
            reverses_tx=original_tx,
        )

        original_tx.status = 'cancelled'
        original_tx.cancelled_by_tx = corrective
        original_tx.save(update_fields=['status', 'cancelled_by_tx'])

        try:
            from dashboard.cache_keys import bump_school_dashboards
            bump_school_dashboards(original_tx.school_id)
        except Exception:
            pass

        try:
            from accounting.models import LedgerEntry
            from django.utils import timezone as dj_tz
            LedgerEntry.objects.create(
                school=original_tx.school,
                scope=LedgerEntry.SCOPE_SCHOOL,
                kind=LedgerEntry.KIND_EXPENSE,
                label=f"Annulation {original_tx.receipt_number}",
                category='fees_reversal',
                amount=abs(Decimal(str(original_tx.amount))),
                entry_date=dj_tz.localdate(),
                notes=reason or '',
                created_by=cancelled_by,
                source_type='transaction',
                source_id=str(corrective.id),
            )
        except Exception:
            logger.exception('[Accounting] ledger auto cancel failed tx=%s', original_tx.id)

        try:
            from core.audit import log_audit
            log_audit(
                action='payment_cancel',
                actor=cancelled_by,
                school=original_tx.school,
                entity_type='transaction',
                entity_id=original_tx.id,
                summary=f'Cancel {original_tx.receipt_number}',
                diff={'reason': reason, 'reversal_id': corrective.id},
            )
        except Exception:
            pass

        logger.info(
            f"[Tracabilite] TX annulée : {original_tx.receipt_number} "
            f"→ REVERSAL : {corrective.receipt_number}"
        )
        return corrective

    # ─────────────────────────────────────────────
    # VÉRIFICATION — reçu unique (QR / n° reçu)
    # ─────────────────────────────────────────────
    @staticmethod
    def _serialize_verify(tx, *, hash_ok, sig_ok, public=False):
        hash_input = TransactionService.hash_input_from_tx(tx)
        ts = TransactionService.format_timestamp(tx.signed_at) if tx.signed_at else ''
        payload = {
            "valid": hash_ok and sig_ok,
            "receipt_number": tx.receipt_number,
            "uuid": str(tx.uuid),
            "tx_type": tx.tx_type,
            "student": tx.student.nom_complet,
            "student_matricule": tx.student.matricule,
            "amount": TransactionService.format_amount(tx.amount),
            "fee_type": tx.fee_type.name,
            "school": tx.school.name,
            "payment_method": tx.get_payment_method_display(),
            "academic_year": tx.academic_year,
            "date": tx.signed_at.isoformat() if tx.signed_at else None,
            "timestamp": ts,
            "status": tx.status,
            # Traçabilité — pour affichage et audit hors-ligne
            "previous_hash": tx.previous_hash,
            "hash": tx.hash,
            "signature": tx.signature,
            "formula": TransactionService.FORMULA,
            "hash_valid": hash_ok,
            "signature_valid": sig_ok,
            "algorithm": TransactionService.ALGORITHM,
            "public_key_url": "/api/verify/public-key/",
        }
        if public:
            # Pas d'IDs internes ni d'entrée de hash brute (surface publique)
            return payload
        payload.update({
            "transaction_id": tx.id,
            "student_id": tx.student_id,
            "reverses_tx_id": tx.reverses_tx_id,
            "hash_input": hash_input,
        })
        return payload

    @staticmethod
    def verify_transaction(tx, *, public=False):
        """Vérifie hash + signature d'une instance Transaction."""
        recalculated = TransactionService.recalculate_hash(tx)
        hash_ok = recalculated == tx.hash
        sig_ok = TransactionService._verify_signature(tx.hash, tx.signature)
        return TransactionService._serialize_verify(
            tx, hash_ok=hash_ok, sig_ok=sig_ok, public=public,
        )

    @staticmethod
    def verify_single(uuid=None, receipt_number=None, *, public=False):
        """
        Vérifie l'authenticité d'un reçu (UUID QR code ou numéro de reçu).
        Accessible publiquement sans authentification.
        """
        from finances.models import Transaction

        qs = Transaction.objects.select_related('student', 'fee_type', 'school')
        try:
            if uuid:
                tx = qs.get(uuid=uuid)
            elif receipt_number:
                tx = qs.get(receipt_number__iexact=str(receipt_number).strip())
            else:
                return {"valid": False, "error": "Indiquez un UUID ou un numéro de reçu."}
        except Transaction.DoesNotExist:
            return {"valid": False, "error": "Reçu introuvable."}
        except Transaction.MultipleObjectsReturned:
            return {"valid": False, "error": "Plusieurs reçus correspondent — utilisez l'UUID."}

        return TransactionService.verify_transaction(tx, public=public)

    @staticmethod
    def verify_lookup(query: str, *, public=False):
        """
        Recherche flexible : UUID, URL /verify/<uuid>, ou numéro de reçu.
        """
        import re
        from uuid import UUID

        q = (query or '').strip()
        if not q:
            return {"valid": False, "error": "Saisissez un numéro de reçu ou un UUID."}

        m = re.search(
            r'([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})',
            q,
        )
        if m:
            try:
                return TransactionService.verify_single(
                    uuid=UUID(m.group(1)), public=public,
                )
            except (ValueError, TypeError):
                pass

        try:
            return TransactionService.verify_single(uuid=UUID(q), public=public)
        except (ValueError, TypeError, AttributeError):
            pass

        return TransactionService.verify_single(receipt_number=q, public=public)

    # ─────────────────────────────────────────────
    # VÉRIFICATION — chaîne globale complète
    # ─────────────────────────────────────────────
    @staticmethod
    def verify_chain(school):
        """
        Rejoue toute la chaîne de transactions d'une école
        (previous_hash → hash → signature RSA) avec la clé publique.
        """
        from finances.models import Transaction
        transactions = Transaction.objects.for_school(school).order_by('created_at')
        errors = []
        previous_hash = 'GENESIS'
        checked = 0

        for tx in transactions:
            checked += 1

            if tx.previous_hash != previous_hash:
                errors.append({
                    "transaction_id": tx.id,
                    "receipt": tx.receipt_number,
                    "error": "Rupture de chaîne détectée",
                    "expected_previous": previous_hash,
                    "found_previous": tx.previous_hash,
                })

            recalculated = TransactionService.recalculate_hash(tx)
            if recalculated != tx.hash:
                errors.append({
                    "transaction_id": tx.id,
                    "receipt": tx.receipt_number,
                    "error": "Hash invalide — données modifiées en base",
                })

            if tx.payload_json and tx.payload_json != TransactionService.hash_input_from_tx(tx):
                errors.append({
                    "transaction_id": tx.id,
                    "receipt": tx.receipt_number,
                    "error": "payload_json incohérent avec la formule de hash",
                })

            if not TransactionService._verify_signature(tx.hash, tx.signature):
                errors.append({
                    "transaction_id": tx.id,
                    "receipt": tx.receipt_number,
                    "error": "Signature RSA invalide",
                })

            previous_hash = tx.hash

        return {
            "school": school.name,
            "checked": checked,
            "valid": len(errors) == 0,
            "errors": errors,
            "message": (
                "Chaîne intègre ✓"
                if not errors
                else f"{len(errors)} anomalie(s) détectée(s)"
            ),
            "formula": TransactionService.FORMULA,
            "algorithm": TransactionService.ALGORITHM,
            "chain_scope": "global_per_school",
        }

    # ─────────────────────────────────────────────
    # CRYPTOGRAPHIE — méthodes privées
    # ─────────────────────────────────────────────

    @staticmethod
    def _load_private_key():
        path = getattr(settings, 'EDUCORE_PRIVATE_KEY_PATH', '/etc/educore/private_key.pem')
        with open(path, 'rb') as f:
            return serialization.load_pem_private_key(f.read(), password=None)

    @staticmethod
    def _load_public_key():
        path = getattr(settings, 'EDUCORE_PUBLIC_KEY_PATH', '/etc/educore/public_key.pem')
        with open(path, 'rb') as f:
            return serialization.load_pem_public_key(f.read())

    @staticmethod
    def _sign(tx_hash: str) -> str:
        """Signe le hash SHA-256 avec la clé privée RSA. Retourne la signature en hex."""
        try:
            private_key = TransactionService._load_private_key()
            signature = private_key.sign(
                tx_hash.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH,
                ),
                hashes.SHA256(),
            )
            return signature.hex()
        except FileNotFoundError:
            if settings.DEBUG:
                logger.warning("[Tracabilite] Clé privée introuvable — signature provisoire activée")
                return f"NO_KEY:{tx_hash[:32]}"
            logger.error("[Tracabilite] Clé privée introuvable en production")
            raise
        except Exception as e:
            if settings.DEBUG:
                logger.error(f"[Tracabilite] Erreur signature RSA : {e}")
                return f"ERROR:{tx_hash[:32]}"
            logger.error(f"[Tracabilite] Erreur signature RSA (production) : {e}")
            raise

    @staticmethod
    def _verify_signature(tx_hash: str, signature_hex: str) -> bool:
        """Vérifie la signature RSA d'un hash. Retourne True si valide."""
        if not signature_hex:
            return False

        if (
            signature_hex.startswith('NO_KEY:')
            or signature_hex.startswith('ERROR:')
            or signature_hex.startswith('PROVISIONAL:')
        ):
            if settings.DEBUG:
                logger.warning(
                    "[Tracabilite] Signature provisoire détectée — vérification ignorée (DEBUG)"
                )
                return True
            logger.error("[Tracabilite] Signature provisoire rejetée hors DEBUG")
            return False

        try:
            public_key = TransactionService._load_public_key()
            public_key.verify(
                bytes.fromhex(signature_hex),
                tx_hash.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH,
                ),
                hashes.SHA256(),
            )
            return True
        except (InvalidSignature, FileNotFoundError, ValueError):
            return False
        except Exception as e:
            logger.error(f"[Tracabilite] Erreur vérification RSA : {e}")
            return False
