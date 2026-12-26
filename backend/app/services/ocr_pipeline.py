"""Receipt line-item OCR (Azure Document Intelligence UK South) & CSV/PDF statement parser."""

from __future__ import annotations

import csv
import io
import logging
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

import httpx

from app.core.config import Settings, get_settings
from app.services.categorization import default_categorize

logger = logging.getLogger("cbudgets.ocr")

_LINE_ITEM_RE = re.compile(
    r"^\s*(?P<desc>[A-Za-z0-9 '&/\-]{2,60}?)\s+[£€$]?(?P<amt>\d+\.\d{2})\s*$"
)
_TOTAL_RE = re.compile(r"(?i)\b(?:total|amount due|to pay)\b\s*[:\-]?\s*[£€$]?(?P<amt>\d+\.\d{2})")
_DATE_RE = re.compile(r"\b(?P<d>\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b")


@dataclass
class ParsedLineItem:
    description: str
    amount: Decimal
    category: str
    bucket: str


@dataclass
class ParsedReceipt:
    merchant: str
    receipt_date: date
    total: Decimal
    line_items: list[ParsedLineItem] = field(default_factory=list)


@dataclass
class ParsedStatementRow:
    txn_date: date
    merchant: str
    amount: Decimal
    currency: str = "GBP"


def _parse_date_token(token: str) -> date:
    if "-" in token:
        return date.fromisoformat(token)
    day, month, year = token.split("/")
    return date(int(year), int(month), int(day))


def _to_decimal(val: str) -> Decimal:
    cleaned = val.replace(",", "").replace("£", "").replace("€", "").replace("$", "").strip()
    return Decimal(cleaned).quantize(Decimal("0.01"))


class OCRPipelineService:
    """Azure Document Intelligence UK South adapter with deterministic local fallback."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def _azure_configured(self) -> bool:
        return bool(
            self._settings.AZURE_DOC_INTEL_ENDPOINT and self._settings.AZURE_DOC_INTEL_KEY
        )

    async def extract_receipt(
        self,
        *,
        raw_bytes: bytes,
        content_type: str,
        inline_text: str | None = None,
    ) -> ParsedReceipt:
        if self._azure_configured and not inline_text:
            try:
                return await self._extract_via_azure_uk(raw_bytes, content_type)
            except Exception as exc:
                logger.warning("Azure OCR failed, falling back to local parser: %s", type(exc).__name__)

        text = inline_text or raw_bytes.decode("utf-8", errors="ignore")
        return self.parse_receipt_text(text)

    async def _extract_via_azure_uk(self, raw_bytes: bytes, content_type: str) -> ParsedReceipt:
        endpoint = self._settings.AZURE_DOC_INTEL_ENDPOINT.rstrip("/")
        url = f"{endpoint}/formrecognizer/documentModels/prebuilt-receipt:analyze?api-version=2023-07-31"
        headers = {
            "Ocp-Apim-Subscription-Key": self._settings.AZURE_DOC_INTEL_KEY,
            "Content-Type": content_type,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            submit = await client.post(url, headers=headers, content=raw_bytes)
            submit.raise_for_status()
            poll_url = submit.headers["operation-location"]
            for _ in range(15):
                res = await client.get(
                    poll_url, headers={"Ocp-Apim-Subscription-Key": self._settings.AZURE_DOC_INTEL_KEY}
                )
                res.raise_for_status()
                body = res.json()
                if body.get("status") == "succeeded":
                    doc = body["analyzeResult"]["documents"][0]["fields"]
                    merchant = doc.get("MerchantName", {}).get("valueString", "Unknown Merchant")
                    raw_date = doc.get("TransactionDate", {}).get("valueDate")
                    r_date = date.fromisoformat(raw_date) if raw_date else date.today()
                    total = Decimal(str(doc.get("Total", {}).get("valueNumber", "0.00"))).quantize(
                        Decimal("0.01")
                    )
                    items: list[ParsedLineItem] = []
                    for item in doc.get("Items", {}).get("valueArray", []):
                        fields = item.get("valueObject", {})
                        desc = fields.get("Description", {}).get("valueString", "Item")
                        amt_raw = fields.get("TotalPrice", {}).get("valueNumber")
                        if amt_raw is not None:
                            amt = Decimal(str(amt_raw)).quantize(Decimal("0.01"))
                            cat, bucket = default_categorize(desc)
                            items.append(
                                ParsedLineItem(description=desc, amount=amt, category=cat, bucket=bucket)
                            )
                    return ParsedReceipt(
                        merchant=merchant, receipt_date=r_date, total=total, line_items=items
                    )
        raise RuntimeError("Azure Document Intelligence analysis timed out.")

    def parse_receipt_text(self, text: str) -> ParsedReceipt:
        """Deterministic line-item receipt parser for plain text / OCR output."""
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            return ParsedReceipt(
                merchant="Unknown Receipt",
                receipt_date=date.today(),
                total=Decimal("0.00"),
                line_items=[],
            )

        merchant = lines[0]
        r_date = date.today()
        total: Decimal | None = None
        items: list[ParsedLineItem] = []

        for line in lines[1:]:
            if d_match := _DATE_RE.search(line):
                try:
                    r_date = _parse_date_token(d_match.group("d"))
                except ValueError:
                    pass
                continue
            if t_match := _TOTAL_RE.search(line):
                total = _to_decimal(t_match.group("amt"))
                continue
            if m := _LINE_ITEM_RE.match(line):
                desc = m.group("desc").strip()
                if desc.lower() in {"subtotal", "tax", "vat", "change", "card"}:
                    continue
                amt = _to_decimal(m.group("amt"))
                cat, bucket = default_categorize(desc)
                items.append(
                    ParsedLineItem(description=desc, amount=amt, category=cat, bucket=bucket)
                )

        if total is None:
            total = sum((i.amount for i in items), start=Decimal("0.00"))
        if not items and total > Decimal("0.00"):
            cat, bucket = default_categorize(merchant)
            items.append(
                ParsedLineItem(description=merchant, amount=total, category=cat, bucket=bucket)
            )
        return ParsedReceipt(
            merchant=merchant,
            receipt_date=r_date,
            total=total.quantize(Decimal("0.01")),
            line_items=items,
        )

    def parse_statement_csv(self, raw_bytes: bytes, inline_text: str | None = None) -> list[ParsedStatementRow]:
        """Parse bank statement CSV (date, merchant/description, amount, [currency])."""
        text = inline_text or raw_bytes.decode("utf-8-sig", errors="ignore")
        reader = csv.DictReader(io.StringIO(text))
        rows: list[ParsedStatementRow] = []
        for row in reader:
            norm_keys = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
            raw_date = norm_keys.get("date") or norm_keys.get("txn_date") or ""
            merchant = (
                norm_keys.get("merchant")
                or norm_keys.get("description")
                or norm_keys.get("narrative")
                or ""
            )
            raw_amt = norm_keys.get("amount") or ""
            currency = (norm_keys.get("currency") or "GBP").upper()[:3]
            if not raw_date or not merchant or not raw_amt:
                continue
            try:
                txn_date = _parse_date_token(raw_date)
                amount = _to_decimal(raw_amt)
            except (ValueError, InvalidOperation):
                continue
            rows.append(
                ParsedStatementRow(
                    txn_date=txn_date,
                    merchant=merchant,
                    amount=amount,
                    currency=currency,
                )
            )
        return rows
