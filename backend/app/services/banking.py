"""TrueLayer UK/EU Open Banking integration with envelope-encrypted token storage.

When TRUELAYER_CLIENT_ID / TRUELAYER_CLIENT_SECRET are absent in dev/test, a
deterministic TrueLayer Sandbox simulator seeds realistic UK transactions so
the entire reconciliation, categorization, and AI insight pipeline runs end-to-end.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.crypto import EnvelopeEncryptionService
from app.db.models import Account, BankConnection, Transaction
from app.services.categories import classify_incoming_transaction
from app.services.categorization import resolve_category

logger = logging.getLogger("cbudgets.banking")


def _truelayer_auth_base(env: str) -> str:
    return "https://auth.truelayer-sandbox.com" if env == "sandbox" else "https://auth.truelayer.com"


def _truelayer_api_base(env: str) -> str:
    return "https://api.truelayer-sandbox.com" if env == "sandbox" else "https://api.truelayer.com"


class TrueLayerService:
    def __init__(
        self,
        settings: Settings | None = None,
        crypto: EnvelopeEncryptionService | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._crypto = crypto or EnvelopeEncryptionService(self._settings.kek_bytes)

    @property
    def _live_configured(self) -> bool:
        return bool(self._settings.TRUELAYER_CLIENT_ID and self._settings.TRUELAYER_CLIENT_SECRET)

    def create_link_token(
        self, *, redirect_uri: str | None = None
    ) -> tuple[str, str, bool]:
        state = secrets.token_urlsafe(24)
        callback = redirect_uri or self._settings.TRUELAYER_REDIRECT_URI
        if not self._live_configured:
            # Sandbox simulation URL handled directly in mobile/dev flows
            params = urlencode(
                {
                    "response_type": "code",
                    "state": state,
                    "scope": "info accounts balance transactions offline_access",
                    "redirect_uri": callback,
                    "sandbox": "true",
                }
            )
            return f"{_truelayer_auth_base('sandbox')}/?{params}", state, True

        params = urlencode(
            {
                "response_type": "code",
                "client_id": self._settings.TRUELAYER_CLIENT_ID,
                "scope": "info accounts balance transactions offline_access",
                "redirect_uri": callback,
                "state": state,
                "providers": "uk-ob-all uk-oauth-all",
            }
        )
        return f"{_truelayer_auth_base(self._settings.TRUELAYER_ENV)}/?{params}", state, False

    async def exchange_and_sync(
        self,
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
        code: str,
        provider: str = "truelayer",
    ) -> tuple[BankConnection, int, int]:
        token_payload = await self._exchange_code(code)
        expires_in = int(token_payload.get("expires_in", 3600))
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

        conn_id = uuid.uuid4()
        encrypted = self._crypto.encrypt_json(token_payload, aad=f"bank_conn:{user_id}:{conn_id}")

        connection = BankConnection(
            id=conn_id,
            user_id=user_id,
            provider=provider,
            provider_connection_id=token_payload.get("connection_id", f"tl_{secrets.token_hex(6)}"),
            encrypted_tokens=encrypted,
            status="active",
            expires_at=expires_at,
        )
        db.add(connection)
        await db.flush()

        accounts_synced, txns_synced = await self._sync_accounts_and_transactions(
            db, user_id=user_id, connection=connection, token_payload=token_payload
        )
        await db.commit()
        return connection, accounts_synced, txns_synced

    async def _exchange_code(self, code: str) -> dict:
        if not self._live_configured:
            if not self._settings.is_dev_or_test:
                raise RuntimeError("TrueLayer credentials missing outside development/testing.")
            return {
                "access_token": f"tl_sandbox_at_{secrets.token_hex(12)}",
                "refresh_token": f"tl_sandbox_rt_{secrets.token_hex(12)}",
                "expires_in": 3600,
                "token_type": "Bearer",
                "mode": "sandbox_simulator",
                "auth_code_hash": hashlib.sha256(code.encode()).hexdigest()[:12],
            }

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"{_truelayer_auth_base(self._settings.TRUELAYER_ENV)}/connect/token",
                data={
                    "grant_type": "authorization_code",
                    "client_id": self._settings.TRUELAYER_CLIENT_ID,
                    "client_secret": self._settings.TRUELAYER_CLIENT_SECRET,
                    "redirect_uri": self._settings.TRUELAYER_REDIRECT_URI,
                    "code": code,
                },
            )
            resp.raise_for_status()
            return resp.json()

    async def _sync_accounts_and_transactions(
        self,
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
        connection: BankConnection,
        token_payload: dict,
    ) -> tuple[int, int]:
        if token_payload.get("mode") == "sandbox_simulator":
            return await self._seed_uk_sandbox_data(db, user_id=user_id, connection=connection)

        # Live TrueLayer Data API v1 call
        access_token = token_payload["access_token"]
        api_base = _truelayer_api_base(self._settings.TRUELAYER_ENV)
        headers = {"Authorization": f"Bearer {access_token}"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            acct_resp = await client.get(f"{api_base}/data/v1/accounts", headers=headers)
            acct_resp.raise_for_status()
            raw_accounts = acct_resp.json().get("results", [])

            txns_count = 0
            for raw_acct in raw_accounts:
                ext_id = str(raw_acct["account_id"])
                bal_resp = await client.get(
                    f"{api_base}/data/v1/accounts/{ext_id}/balance", headers=headers
                )
                balance = Decimal("0.00")
                if bal_resp.status_code == 200:
                    bal_results = bal_resp.json().get("results", [])
                    if bal_results:
                        balance = Decimal(str(bal_results[0].get("available", "0.00")))

                account = Account(
                    connection_id=connection.id,
                    user_id=user_id,
                    external_account_id=ext_id,
                    display_name=raw_acct.get("display_name", "UK Account"),
                    account_type=raw_acct.get("account_type", "TRANSACTION"),
                    currency=raw_acct.get("currency", "GBP"),
                    balance=balance,
                )
                db.add(account)
                await db.flush()

                tx_resp = await client.get(
                    f"{api_base}/data/v1/accounts/{ext_id}/transactions", headers=headers
                )
                if tx_resp.status_code == 200:
                    for raw_tx in tx_resp.json().get("results", []):
                        merchant = raw_tx.get("merchant_name") or raw_tx.get("description", "Unknown")
                        amount = Decimal(str(raw_tx["amount"])).quantize(Decimal("0.01"))
                        if amount > Decimal("0.00"):
                            norm, cat, bucket = await classify_incoming_transaction(
                                db, user_id=user_id, merchant=merchant
                            )
                        else:
                            norm, cat, bucket = await resolve_category(
                                db, user_id=user_id, merchant=merchant
                            )
                        txn_date = date.fromisoformat(str(raw_tx["timestamp"])[:10])
                        db.add(
                            Transaction(
                                account_id=account.id,
                                user_id=user_id,
                                merchant=merchant,
                                normalized_merchant=norm,
                                amount=amount,
                                currency=raw_tx.get("currency", account.currency),
                                txn_date=txn_date,
                                category=cat,
                                bucket=bucket,
                                external_id=str(raw_tx.get("transaction_id", "")),
                                source="open_banking",
                                raw_metadata={"provider": connection.provider},
                            )
                        )
                        txns_count += 1

            # Also import UK credit cards via TrueLayer Data API /data/v1/cards
            cards_resp = await client.get(f"{api_base}/data/v1/cards", headers=headers)
            raw_cards = cards_resp.json().get("results", []) if cards_resp.status_code == 200 else []
            for raw_card in raw_cards:
                ext_id = str(raw_card["account_id"])
                card_bal_resp = await client.get(
                    f"{api_base}/data/v1/cards/{ext_id}/balance", headers=headers
                )
                card_balance = Decimal("0.00")
                credit_limit: Decimal | None = None
                if card_bal_resp.status_code == 200:
                    c_results = card_bal_resp.json().get("results", [])
                    if c_results:
                        card_balance = -abs(Decimal(str(c_results[0].get("current", "0.00"))))
                        if c_results[0].get("credit_limit") is not None:
                            credit_limit = Decimal(str(c_results[0]["credit_limit"])).quantize(
                                Decimal("0.01")
                            )

                card_account = Account(
                    connection_id=connection.id,
                    user_id=user_id,
                    external_account_id=ext_id,
                    display_name=raw_card.get("display_name", "UK Credit Card"),
                    account_type="CREDIT_CARD",
                    currency=raw_card.get("currency", "GBP"),
                    balance=card_balance,
                    credit_limit=credit_limit,
                )
                db.add(card_account)
                await db.flush()

                c_tx_resp = await client.get(
                    f"{api_base}/data/v1/cards/{ext_id}/transactions", headers=headers
                )
                if c_tx_resp.status_code == 200:
                    for raw_tx in c_tx_resp.json().get("results", []):
                        merchant = raw_tx.get("merchant_name") or raw_tx.get("description", "Card Purchase")
                        amount = Decimal(str(raw_tx["amount"])).quantize(Decimal("0.01"))
                        norm, cat, bucket = await resolve_category(
                            db, user_id=user_id, merchant=merchant
                        )
                        txn_date = date.fromisoformat(str(raw_tx["timestamp"])[:10])
                        db.add(
                            Transaction(
                                account_id=card_account.id,
                                user_id=user_id,
                                merchant=merchant,
                                normalized_merchant=norm,
                                amount=amount,
                                currency=raw_tx.get("currency", card_account.currency),
                                txn_date=txn_date,
                                category=cat,
                                bucket=bucket,
                                external_id=str(raw_tx.get("transaction_id", "")),
                                source="open_banking_card",
                                raw_metadata={"provider": connection.provider, "card": True},
                            )
                        )
                        txns_count += 1

            return len(raw_accounts) + len(raw_cards), txns_count

    async def _seed_uk_sandbox_data(
        self,
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
        connection: BankConnection,
    ) -> tuple[int, int]:
        today = date.today()
        account = Account(
            connection_id=connection.id,
            user_id=user_id,
            external_account_id=f"mock-uk-curr-{user_id.hex[:6]}",
            display_name="UK Current Account (Sandbox)",
            account_type="TRANSACTION",
            currency="GBP",
            balance=Decimal("2450.00"),
        )
        db.add(account)
        await db.flush()

        # Realistic 3-month history + current month incl. recurring price hike & Tesco £60 receipt candidate
        sample_rows: list[tuple[str, Decimal, date]] = [
            # Income
            ("ACME UK LTD PAYROLL", Decimal("3200.00"), today.replace(day=1)),
            # Normal Transfer In (not salary)
            ("FRIEND BANK TRANSFER", Decimal("150.00"), today - timedelta(days=2)),
            # Previous month Income & Transfer In for monthly filter testing
            ("ACME UK LTD PAYROLL", Decimal("3200.00"), (today.replace(day=1) - timedelta(days=20)).replace(day=1)),
            # Entertainment
            ("ODEON CINEMA LONDON", Decimal("-18.50"), today - timedelta(days=3)),
            # Recurring Netflix with price increase (30 days apart)
            ("NETFLIX UK", Decimal("-10.99"), today - timedelta(days=90)),
            ("NETFLIX UK", Decimal("-10.99"), today - timedelta(days=60)),
            ("NETFLIX UK", Decimal("-10.99"), today - timedelta(days=30)),
            ("NETFLIX UK", Decimal("-15.99"), today),
            # Recurring Rent
            ("LONDON PROPERTY RENT LTD", Decimal("-1250.00"), today - timedelta(days=60)),
            ("LONDON PROPERTY RENT LTD", Decimal("-1250.00"), today - timedelta(days=30)),
            ("LONDON PROPERTY RENT LTD", Decimal("-1250.00"), today),
            # Historical dining (for 3-month rolling anomaly)
            ("DELIVEROO LONDON", Decimal("-35.00"), today - timedelta(days=92)),
            ("DELIVEROO LONDON", Decimal("-40.00"), today - timedelta(days=62)),
            ("DELIVEROO LONDON", Decimal("-42.00"), today - timedelta(days=32)),
            # Current month dining spike
            ("DELIVEROO LONDON", Decimal("-68.50"), today - timedelta(days=2)),
            ("DISHOOM SHOREDITCH", Decimal("-74.00"), today - timedelta(days=1)),
            # Exact Tesco £60.00 candidate for receipt line-item reconciliation demo
            ("TESCO STORES 2418", Decimal("-60.00"), today - timedelta(days=1)),
            # Savings transfer
            ("VANGUARD UK ISA", Decimal("-350.00"), today - timedelta(days=3)),
            # Transport
            ("TFL TRAVEL CHARGE", Decimal("-42.60"), today - timedelta(days=4)),
        ]

        created = 0
        for idx, (merchant, amount, txn_date) in enumerate(sample_rows):
            if amount > Decimal("0.00"):
                norm, cat, bucket = await classify_incoming_transaction(
                    db, user_id=user_id, merchant=merchant
                )
            else:
                norm, cat, bucket = await resolve_category(db, user_id=user_id, merchant=merchant)
            db.add(
                Transaction(
                    account_id=account.id,
                    user_id=user_id,
                    merchant=merchant,
                    normalized_merchant=norm,
                    amount=amount,
                    currency="GBP",
                    txn_date=txn_date,
                    category=cat,
                    bucket=bucket,
                    external_id=f"sim-{connection.id.hex[:8]}-{idx}",
                    source="open_banking",
                    raw_metadata={"simulator": True},
                )
            )
            created += 1

        # Seed a realistic UK Credit Card account & transactions (TrueLayer /cards simulator)
        credit_card = Account(
            connection_id=connection.id,
            user_id=user_id,
            external_account_id=f"mock-uk-cc-{user_id.hex[:6]}",
            display_name="UK Rewards Credit Card (Sandbox)",
            account_type="CREDIT_CARD",
            currency="GBP",
            balance=Decimal("-420.00"),
            credit_limit=Decimal("2500.00"),
        )
        db.add(credit_card)
        await db.flush()

        card_rows: list[tuple[str, Decimal, date]] = [
            ("AMAZON UK MARKETPLACE", Decimal("-129.00"), today - timedelta(days=5)),
            ("PRET A MANGER LONDON", Decimal("-14.50"), today - timedelta(days=2)),
            ("CREDIT CARD REPAYMENT", Decimal("200.00"), today - timedelta(days=10)),
        ]
        for idx, (merchant, amount, txn_date) in enumerate(card_rows):
            if amount > Decimal("0.00"):
                norm, cat, bucket = await classify_incoming_transaction(
                    db, user_id=user_id, merchant=merchant
                )
            else:
                norm, cat, bucket = await resolve_category(db, user_id=user_id, merchant=merchant)
            db.add(
                Transaction(
                    account_id=credit_card.id,
                    user_id=user_id,
                    merchant=merchant,
                    normalized_merchant=norm,
                    amount=amount,
                    currency="GBP",
                    txn_date=txn_date,
                    category=cat,
                    bucket=bucket,
                    external_id=f"sim-cc-{connection.id.hex[:8]}-{idx}",
                    source="open_banking_card",
                    raw_metadata={"simulator": True, "card": True},
                )
            )
            created += 1
        return 2, created

    def verify_webhook_signature(self, payload: bytes, signature: str | None) -> bool:
        if not self._settings.TRUELAYER_WEBHOOK_SECRET:
            return self._settings.is_dev_or_test
        if not signature:
            return False
        expected = hmac.new(
            self._settings.TRUELAYER_WEBHOOK_SECRET.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    async def revoke_user_connections(self, db: AsyncSession, *, user_id: uuid.UUID) -> int:
        """Decrypt & revoke all active bank tokens during GDPR Article 17 erasure."""
        result = await db.execute(
            select(BankConnection).where(BankConnection.user_id == user_id)
        )
        connections = list(result.scalars().all())
        for conn in connections:
            try:
                aad = f"bank_conn:{user_id}:{conn.id}"
                tokens = self._crypto.decrypt_json(conn.encrypted_tokens, aad=aad)
                if self._live_configured and tokens.get("access_token"):
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        await client.delete(
                            f"{_truelayer_api_base(self._settings.TRUELAYER_ENV)}/data/v1/me",
                            headers={"Authorization": f"Bearer {tokens['access_token']}"},
                        )
            except Exception as exc:
                logger.warning("Best-effort token revocation failed: %s", type(exc).__name__)
            conn.status = "revoked"
        return len(connections)
