import argparse
import json
import os
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Iterable

import fitz
import torch
from PIL import Image
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration


DEFAULT_MODEL_ID = "Qwen/Qwen2.5-VL-3B-Instruct"
OUTPUT_KEYS = (
    "invoice_date",
    "invoice_number",
    "supplier_name",
    "supplier_ice",
    "amount",
    "currency",
    "designation",
)

CLIENT_ICE = "001448022000032"
CLIENT_NAME = "TANGER ALLIANCE"
MONTH_MAP = {
    "JAN": 1,
    "JAN.": 1,
    "JANV": 1,
    "JANV.": 1,
    "JANVIER": 1,
    "JANUARY": 1,
    "FEB": 2,
    "FEB.": 2,
    "FEBRUARY": 2,
    "FEV": 2,
    "FEV.": 2,
    "FEVR": 2,
    "FEVR.": 2,
    "FEVRIER": 2,
    "MAR": 3,
    "MAR.": 3,
    "MARCH": 3,
    "MARS": 3,
    "MARS.": 3,
    "APR": 4,
    "APR.": 4,
    "APRIL": 4,
    "AVR": 4,
    "AVR.": 4,
    "AVRIL": 4,
    "MAY": 5,
    "MAY.": 5,
    "MAI": 5,
    "MAI.": 5,
    "JUN": 6,
    "JUN.": 6,
    "JUNE": 6,
    "JUIN": 6,
    "JUIN.": 6,
    "JUL": 7,
    "JUL.": 7,
    "JULY": 7,
    "JUIL": 7,
    "JUIL.": 7,
    "JUILLET": 7,
    "AUG": 8,
    "AUG.": 8,
    "AUGUST": 8,
    "AOU": 8,
    "AOU.": 8,
    "AOUT": 8,
    "AOUT.": 8,
    "SEP": 9,
    "SEP.": 9,
    "SEPT": 9,
    "SEPT.": 9,
    "SEPTEMBER": 9,
    "SEPTEMBRE": 9,
    "OCT": 10,
    "OCT.": 10,
    "OCTOBER": 10,
    "OCTOBRE": 10,
    "NOV": 11,
    "NOV.": 11,
    "NOVEMBER": 11,
    "NOVEMBRE": 11,
    "DEC": 12,
    "DEC.": 12,
    "DECEMBER": 12,
    "DECEMBRE": 12,
}

PROMPT = """You are an expert system for extracting structured data from invoices.

Extract only visible information from the provided invoice image(s).
Return ONLY one valid JSON object with exactly this schema:
{
  "invoice_date": "",
  "invoice_number": "",
  "supplier_name": "",
  "supplier_ice": null,
  "amount": "",
  "currency": "",
  "designation": ""
}

Rules:
- invoice_date: invoice date only, not delivery date. Use YYYY-MM-DD if possible.
- invoice_number: exact invoice number.
- supplier_name: issuing company.
- supplier_ice: supplier ICE only. It must be a 15-digit number. Do NOT return the client ICE. If not found, return null.
- amount: final total to pay (TTC / Total), numeric string only.
- currency: 3-letter code only, like MAD, EUR, USD.
- designation: concise summary of the goods/services, 1-2 short lines max.
- If a string field is missing or uncertain, return "".
- If supplier_ice is missing or uncertain, return null.
- No explanations, no markdown, no extra keys, no surrounding text."""


def normalize_input_path(value: str) -> str:
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {"'", '"'}:
        cleaned = cleaned[1:-1].strip()
    return cleaned


def normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def normalize_upper(value: str) -> str:
    return normalize_whitespace(value).upper()


def fold_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return normalize_whitespace(text).upper()


def month_token_to_number(value: str) -> int | None:
    token = fold_text(value).replace(" ", "")
    token = token.rstrip(".")
    if not token:
        return None

    exact = MONTH_MAP.get(token)
    if exact is not None:
        return exact

    prefix_map = {
        "JAN": 1,
        "FEB": 2,
        "FEV": 2,
        "MAR": 3,
        "APR": 4,
        "AVR": 4,
        "MAI": 5,
        "MAY": 5,
        "JUN": 6,
        "JUI": 6,
        "JUL": 7,
        "JUIL": 7,
        "AOU": 8,
        "AUG": 8,
        "SEP": 9,
        "SEPT": 9,
        "OCT": 10,
        "NOV": 11,
        "DEC": 12,
    }
    for prefix, month in sorted(prefix_map.items(), key=lambda item: len(item[0]), reverse=True):
        if token.startswith(prefix):
            if prefix == "JUI" and token.startswith("JUIL"):
                continue
            return month
    return None


def normalize_number(value: str) -> str:
    cleaned = re.sub(r"[^0-9,.\s]", "", value or "").replace(" ", "")
    if not cleaned:
        return ""
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            return cleaned.replace(".", "").replace(",", ".")
        return cleaned.replace(",", "")
    if cleaned.count(",") > 1:
        return cleaned.replace(",", "")
    if cleaned.count(".") > 1:
        return cleaned.replace(".", "")
    if "," in cleaned:
        head, tail = cleaned.rsplit(",", 1)
        if len(tail) == 2:
            return head.replace(",", "") + "." + tail
        return cleaned.replace(",", "")
    if "." in cleaned:
        head, tail = cleaned.rsplit(".", 1)
        if len(tail) == 2:
            return head.replace(".", "") + "." + tail
        return cleaned.replace(".", "")
    return cleaned


def number_to_float(value: str) -> float | None:
    normalized = normalize_number(value)
    if not normalized:
        return None


def pick_page_indices(page_count: int, max_pages: int) -> list[int]:
    if page_count <= 0:
        return []
    if max_pages <= 1:
        return [0]

    # Keep all pages only for very short invoices. On a 6 GB GPU, 4+ pages at
    # high resolution can easily trigger OOM with Qwen2.5-VL-3B.
    if page_count <= min(3, max_pages):
        return list(range(page_count))

    if page_count == 4:
        if max_pages >= 4:
            return [0, 1, 2, 3]
        if max_pages >= 3:
            return [0, 2, 3]
        return [0, 3]

    if max_pages >= page_count and page_count <= 3:
        return list(range(page_count))

    # For long invoices, prefer the first two pages and the last two pages.
    if max_pages >= 4 and page_count >= 5:
        return [0, 1, page_count - 2, page_count - 1]

    preferred = [0, 1, page_count - 1]
    indices = []
    for index in preferred:
        if 0 <= index < page_count and index not in indices:
            indices.append(index)
        if len(indices) >= max_pages:
            return sorted(indices)

    remaining = max_pages - len(indices)
    if remaining > 0:
        start = 2
        end = max(2, page_count - 2)
        span = max(1, end - start)
        for i in range(remaining):
            if remaining == 1:
                candidate = start + span // 2
            else:
                candidate = round(start + i * span / max(1, remaining - 1))
            candidate = min(max(candidate, 2), page_count - 2)
            if candidate not in indices:
                indices.append(candidate)

    return sorted(indices)


def normalize_currency(value: str) -> str:
    token = normalize_whitespace(value).upper()
    mapping = {
        "DH": "MAD",
        "DHS": "MAD",
        "EURO": "EUR",
        "EUROS": "EUR",
    }
    if token in mapping:
        return mapping[token]
    if re.fullmatch(r"[A-Z]{3}", token):
        return token
    return ""


def parse_date(value: str) -> str:
    raw = normalize_whitespace(value)
    match = re.match(r"^(\d{1,4})[\/\-.](\d{1,2})[\/\-.](\d{1,4})$", raw)
    if match:
        first, second, third = match.groups()
        if len(first) == 4:
            year, month, day = int(first), int(second), int(third)
        else:
            day, month, year = int(first), int(second), int(third)
            if year < 100:
                year += 2000
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return ""
        return f"{year:04d}-{month:02d}-{day:02d}"

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return raw

    month_match = re.match(
        r"^(\d{1,2})[\s\/\-.]+([A-Za-zÀ-ÿ]{3,12})[\s\/\-.]+(\d{2,4})$",
        raw,
        re.IGNORECASE,
    )
    if month_match:
        day_text, month_text, year_text = month_match.groups()
        day = int(day_text)
        month = month_token_to_number(month_text)
        year = int(year_text)
        if year < 100:
            year += 2000
        if month and 1 <= day <= 31:
            return f"{year:04d}-{month:02d}-{day:02d}"

    reverse_month_match = re.match(
        r"^([A-Za-zÀ-ÿ]{3,12})[\s\/\-.]+(\d{1,2})[\s\/\-.]+(\d{2,4})$",
        raw,
        re.IGNORECASE,
    )
    if reverse_month_match:
        month_text, day_text, year_text = reverse_month_match.groups()
        day = int(day_text)
        month = month_token_to_number(month_text)
        year = int(year_text)
        if year < 100:
            year += 2000
        if month and 1 <= day <= 31:
            return f"{year:04d}-{month:02d}-{day:02d}"

    return ""


def extract_date_candidates_from_line(text: str) -> list[str]:
    patterns = (
        r"\b\d{1,2}[\/\-.]\d{1,2}[\/\-.]\d{2,4}\b",
        r"\b\d{4}[\/\-.]\d{1,2}[\/\-.]\d{1,2}\b",
        r"\b\d{1,2}[\s\/\-.]+[A-Za-zÀ-ÿ]{3,12}[\s\/\-.]+\d{2,4}\b",
        r"\b[A-Za-zÀ-ÿ]{3,12}[\s\/\-.]+\d{1,2}[\s\/\-.]+\d{2,4}\b",
    )
    candidates = []
    for pattern in patterns:
        candidates.extend(re.findall(pattern, text))
    return candidates


def choose_invoice_date_from_text(text: str) -> str | None:
    if not text:
        return None

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidates: list[tuple[int, str]] = []
    positive_keywords = (
        "FACTURE",
        "INVOICE",
        "DATE FACTURE",
        "DATE INVOICE",
        "INVOICE DATE",
        "DATE DE FACTURATION",
        "DATE",
    )
    negative_keywords = (
        "LIVRAISON",
        "DELIVERY",
        "DUE",
        "ECHEANCE",
        "E CHEANCE",
        "BON DE LIVRAISON",
        "DATE DE LIVRAISON",
    )
    header_keywords = (
        "PIECE",
        "CODE CLIENT",
        "NUMERO DU CONTRAT CLIENT",
    )

    for index, line in enumerate(lines):
        folded = fold_text(line)
        dates = extract_date_candidates_from_line(line)
        if not dates:
            continue

        score = 0
        for keyword in positive_keywords:
            if keyword in folded:
                score = max(score, 6 if keyword != "DATE" else 2)
        for keyword in negative_keywords:
            if keyword in folded:
                score -= 5
        if any(keyword in folded for keyword in header_keywords):
            score += 5

        for raw_date in dates:
            parsed = parse_date(raw_date)
            if parsed:
                candidates.append((score, parsed))

        if (
            "DATE" in folded
            and ("CODE CLIENT" in folded or "PIECE" in folded)
            and index + 1 < len(lines)
        ):
            next_line = lines[index + 1]
            for raw_date in extract_date_candidates_from_line(next_line):
                parsed = parse_date(raw_date)
                if parsed:
                    candidates.append((10, parsed))

    if not candidates:
        all_dates = []
        for line in lines:
            for raw_date in extract_date_candidates_from_line(line):
                parsed = parse_date(raw_date)
                if parsed:
                    all_dates.append(parsed)
        if len(all_dates) == 1:
            return all_dates[0]
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    if candidates[0][0] < 0:
        return None
    return candidates[0][1]


def is_tmpa_invoice(text: str) -> bool:
    folded = fold_text(text)
    markers = (
        "TANGER MED",
        "PORT AUTHORITY",
        "PIECE",
        "CODE CLIENT",
        CLIENT_NAME,
    )
    hits = sum(1 for marker in markers if marker in folded)
    return hits >= 4


def detect_tanger_alliance_as_customer(text: str) -> bool:
    upper = fold_text(text)
    if CLIENT_NAME not in upper:
        return False

    markers = (
        "DESTINATAIRE",
        "CLIENT",
        "CUSTOMER",
        "BILL TO",
        "SHIP TO",
        "ADRESSE DE LIVRAISON",
        "CODE CLIENT",
        "REFERENCE COMMANDE CLIENT",
        "R??F. COMMANDE CLIENT",
        "R?????F. COMMANDE CLIENT",
    )
    for marker in markers:
        pos = upper.find(marker)
        if pos == -1:
            continue
        window_start = max(0, pos - 250)
        window_end = min(len(upper), pos + 250)
        if CLIENT_NAME in upper[window_start:window_end]:
            return True
    return False


def looks_like_company_name(line: str) -> bool:
    cleaned = normalize_whitespace(line)
    if not cleaned:
        return False
    upper = cleaned.upper()
    if CLIENT_NAME in upper:
        return False
    if len(cleaned) < 3 or len(cleaned) > 80:
        return False
    blockers = (
        "ICE",
        "IF",
        "RC",
        "PATENTE",
        "ADRESSE",
        "ADDRESS",
        "TEL",
        "FAX",
        "EMAIL",
        "@",
        "WWW",
        "HTTP",
        "PAGE ",
        "N° PIÈCE",
        "NÂ° PIÃ¨CE",
        "DATE",
        "CODE CLIENT",
        "REF",
        "RÉF",
        "RÃ‰F",
    )
    if any(blocker in upper for blocker in blockers):
        return False
    alpha_count = sum(ch.isalpha() for ch in cleaned)
    if alpha_count < 3:
        return False
    return True


def choose_supplier_name_from_text(text: str) -> str | None:
    if not text:
        return None

    lines = [normalize_whitespace(line) for line in text.splitlines() if normalize_whitespace(line)]
    preferred = []
    fallback = []

    # Try header combinations like "TANGER MED" + "PORT AUTHORITY".
    for index in range(min(len(lines) - 1, 12)):
        first = lines[index]
        second = lines[index + 1]
        if looks_like_company_name(first) and looks_like_company_name(second):
            combined = f"{first} {second}"
            upper = combined.upper()
            if CLIENT_NAME not in upper and len(combined) <= 80:
                score = 8
                if index < 6:
                    score += 3
                preferred.append((score, combined))

    for index, line in enumerate(lines[:25]):
        if not looks_like_company_name(line):
            continue
        upper = line.upper()
        score = 0
        if any(token in upper for token in ("SARL", "S.A", "SA", "SAS", "LTD", "LLC", "INC")):
            score += 5
        if "AUTHORITY" in upper or "PORT AUTHORITY" in upper:
            score += 5
        if index < 8:
            score += 3
        if len(line.split()) <= 6:
            score += 2
        if score >= 5:
            preferred.append((score, line))
        else:
            fallback.append((score, line))

    if preferred:
        preferred.sort(key=lambda item: item[0], reverse=True)
        return preferred[0][1]
    if fallback:
        fallback.sort(key=lambda item: item[0], reverse=True)
        return fallback[0][1]
    return None


def normalize_supplier_ice(value) -> str | None:
    if value is None:
        return None
    text = normalize_whitespace(str(value))
    if not text or text.lower() == "null":
        return None

    match = re.search(r"\b(\d{15})\b", text)
    if not match:
        digits = re.sub(r"\D", "", text)
        if len(digits) == 15:
            match_value = digits
        else:
            return None
    else:
        match_value = match.group(1)

    if match_value == CLIENT_ICE:
        return None
    return match_value


def normalize_json_payload(data: dict) -> dict:
    result = {key: "" for key in OUTPUT_KEYS}
    result["supplier_ice"] = None
    for key in OUTPUT_KEYS:
        value = data.get(key, None if key == "supplier_ice" else "")
        if key == "supplier_ice":
            result[key] = normalize_supplier_ice(value)
            continue
        if value is None:
            value = ""
        result[key] = normalize_whitespace(str(value))

    result["invoice_date"] = parse_date(result["invoice_date"])
    result["amount"] = normalize_number(result["amount"])
    result["currency"] = normalize_currency(result["currency"])
    if result["designation"]:
        result["designation"] = result["designation"][:220]
    return result


def extract_first_json_block(text: str) -> dict:
    text = text.strip()
    try:
        return normalize_json_payload(json.loads(text))
    except Exception:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return normalize_json_payload({})

    candidate = match.group(0)
    try:
        return normalize_json_payload(json.loads(candidate))
    except Exception:
        return normalize_json_payload({})


def render_pdf_pages(path: Path, max_pages: int) -> list[Image.Image]:
    doc = fitz.open(path)
    images = []
    page_indices = pick_page_indices(len(doc), max_pages)
    render_scale = float(os.getenv("QWEN_RENDER_SCALE", "1.5"))
    for index in page_indices:
        page = doc[index]
        pix = page.get_pixmap(matrix=fitz.Matrix(render_scale, render_scale), alpha=False)
        mode = "RGB" if pix.n < 4 else "RGBA"
        image = Image.frombytes(mode, [pix.width, pix.height], pix.samples).convert("RGB")
        images.append(image)
    return images


def render_pdf_page_indices(path: Path, page_indices: list[int]) -> list[Image.Image]:
    doc = fitz.open(path)
    images = []
    render_scale = float(os.getenv("QWEN_RENDER_SCALE", "1.5"))
    for index in page_indices:
        if not (0 <= index < len(doc)):
            continue
        page = doc[index]
        pix = page.get_pixmap(matrix=fitz.Matrix(render_scale, render_scale), alpha=False)
        mode = "RGB" if pix.n < 4 else "RGBA"
        image = Image.frombytes(mode, [pix.width, pix.height], pix.samples).convert("RGB")
        images.append(image)
    return images


def load_images(path: Path, max_pages: int) -> list[Image.Image]:
    if path.suffix.lower() == ".pdf":
        return render_pdf_pages(path, max_pages=max_pages)
    with Image.open(path) as image:
        return [image.convert("RGB")]


def extract_pdf_text(path: Path, max_pages: int | None) -> str:
    if path.suffix.lower() != ".pdf":
        return ""
    doc = fitz.open(path)
    parts = []
    limit = len(doc) if max_pages is None else min(len(doc), max_pages)
    for index in range(limit):
        text = doc[index].get_text("text")
        if text and text.strip():
            parts.append(text)
    return "\n".join(parts)


@lru_cache(maxsize=2)
def get_easyocr_reader():
    import easyocr
    import numpy as np

    reader = easyocr.Reader(["en", "fr"], gpu=torch.cuda.is_available())
    return reader, np


def extract_ocr_text_from_images(images: list[Image.Image]) -> str:
    reader, np = get_easyocr_reader()
    parts = []
    for image in images:
        lines = reader.readtext(np.array(image), detail=0, paragraph=True)
        parts.extend(line.strip() for line in lines if line and line.strip())
    return "\n".join(parts)


def extract_sidecar_ocr_text(path: Path) -> str:
    candidates = []
    if path.parent.name.lower() == "factures":
        candidates.append(path.parent.parent / "Inputs" / f"{path.stem}.txt")

    for parent in path.parents:
        candidates.append(parent / "DATA" / "Inputs" / f"{path.stem}.txt")

    for candidate in candidates:
        if candidate.exists():
            return candidate.read_text(encoding="utf-8", errors="ignore")
    return ""


def extract_visible_text(path: Path, max_pages: int) -> str:
    pdf_text = extract_pdf_text(path, max_pages=max_pages)
    sidecar_text = extract_sidecar_ocr_text(path)
    if pdf_text.strip() and sidecar_text.strip():
        return pdf_text + "\n" + sidecar_text
    if pdf_text.strip():
        return pdf_text
    if sidecar_text.strip():
        return sidecar_text
    images = load_images(path, max_pages=max_pages)
    return extract_ocr_text_from_images(images)


def extract_amount_fallback_text(path: Path, max_pages: int) -> str:
    if path.suffix.lower() != ".pdf":
        return extract_visible_text(path, max_pages=max_pages)

    full_pdf_text = extract_pdf_text(path, max_pages=None)
    if full_pdf_text.strip():
        return full_pdf_text

    doc = fitz.open(path)
    last = len(doc) - 1
    indices = sorted({0, min(1, last), max(0, last - 1), last})
    images = render_pdf_page_indices(path, indices)
    return extract_ocr_text_from_images(images)


def extract_amounts_from_line(text: str) -> list[str]:
    matches = re.findall(r"(?<!\d)((?:\d{1,3}(?:[ .,]\d{3})+|\d+)[.,]\d{2})(?!\d)", text)
    cleaned = []
    for item in matches:
        number = normalize_number(item)
        if not number:
            continue
        if re.fullmatch(r"\d{15}", re.sub(r"\D", "", item)):
            continue
        cleaned.append(number)
    return cleaned


def choose_supplier_ice_from_text(text: str) -> str | None:
    if not text:
        return None

    matches = list(re.finditer(r"\b\d{15}\b", text))
    candidates = []
    for match in matches:
        digits = match.group(0)
        if digits == CLIENT_ICE:
            continue
        start, end = match.span()
        context = text[max(0, start - 80) : min(len(text), end + 80)]
        lower = context.lower()
        score = 0
        if "ice" in lower:
            score += 6
        if "client" in lower or "alliance" in lower or CLIENT_ICE in context:
            score -= 8
        if "tanger alliance" in lower:
            score -= 8
        if "societe" in lower or "société" in lower or "technologies" in lower:
            score += 2
        score += start // 1000
        candidates.append((score, start, digits))

    if not candidates:
        return None

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return candidates[0][2]


def supplier_lookup_key(value: str) -> str:
    text = fold_text(value)
    text = re.sub(r"\b(SARL|S\.A\.R\.L|SA|S\.A|AU|LTD|LLC|INC|GMBH|SAS)\b", " ", text)
    text = re.sub(r"[^A-Z0-9]+", " ", text)
    return normalize_whitespace(text)


def supplier_compact_key(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", supplier_lookup_key(value))


def read_supplier_json_value(raw_text: str, key: str):
    try:
        data = json.loads(raw_text)
        return data.get(key)
    except Exception:
        match = re.search(rf'"{re.escape(key)}"\s*:\s*("([^"]*)"|null|[0-9.]+)', raw_text)
        if not match:
            return None
        value = match.group(1)
        if value == "null":
            return None
        if value.startswith('"') and value.endswith('"'):
            return value[1:-1]
        return value


@lru_cache(maxsize=1)
def load_supplier_ice_lookup() -> dict[str, str]:
    project_root = Path(__file__).resolve().parents[2]
    output_dir = Path(os.getenv("SUPPLIER_ICE_OUTPUT_DIR", project_root / "DATA" / "output"))
    counts: dict[str, dict[str, int]] = {}

    if not output_dir.exists():
        return {}

    for json_path in output_dir.glob("*.json"):
        raw_text = json_path.read_text(encoding="utf-8", errors="ignore")
        supplier_name = normalize_whitespace(str(read_supplier_json_value(raw_text, "supplier_name") or ""))
        supplier_ice = normalize_supplier_ice(read_supplier_json_value(raw_text, "supplier_ice"))
        if not supplier_name or not supplier_ice:
            continue

        for key in {supplier_lookup_key(supplier_name), supplier_compact_key(supplier_name)}:
            if not key:
                continue
            counts.setdefault(key, {})
            counts[key][supplier_ice] = counts[key].get(supplier_ice, 0) + 1

    lookup = {}
    for key, ice_counts in counts.items():
        lookup[key] = sorted(ice_counts.items(), key=lambda item: item[1], reverse=True)[0][0]
    return lookup


def choose_supplier_ice_from_known_suppliers(supplier_name: str) -> str | None:
    if not supplier_name:
        return None

    lookup = load_supplier_ice_lookup()
    if not lookup:
        return None

    normalized = supplier_lookup_key(supplier_name)
    compact = supplier_compact_key(supplier_name)
    if normalized in lookup:
        return lookup[normalized]
    if compact in lookup:
        return lookup[compact]

    best_score = 0.0
    best_ice = None
    for key, ice in lookup.items():
        if len(key) < 4:
            continue
        if compact and (compact in key or key in compact):
            score = 0.94
        else:
            score = SequenceMatcher(None, normalized, key).ratio()
        if score > best_score:
            best_score = score
            best_ice = ice

    if best_score >= 0.88:
        return best_ice
    return None


def choose_amount_from_text(text: str) -> str | None:
    if not text:
        return None

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidates: list[tuple[int, float, str]] = []
    keyword_scores = (
        ("invoice total", 12),
        ("total value inc gst", 12),
        ("grand total", 12),
        ("amount due", 12),
        ("net amount", 11),
        ("montant ttc", 11),
        ("total ttc", 11),
        ("invoice value", 10),
        ("total value", 10),
        ("montant total", 10),
        ("total ht", 8),
        ("total", 6),
    )

    for index, line in enumerate(lines):
        lower = line.lower()
        best_line_score = 0
        for keyword, score in keyword_scores:
            if keyword in lower:
                best_line_score = max(best_line_score, score)
        if best_line_score == 0:
            continue

        line_amounts = extract_amounts_from_line(line)
        if line_amounts:
            for amount in line_amounts[-3:]:
                value = number_to_float(amount)
                if value is None:
                    continue
                score = best_line_score
                if "vat" in lower or "tva" in lower:
                    score -= 4
                if value > 0:
                    candidates.append((score, value, amount))

        for next_line in lines[index + 1 : index + 3]:
            next_amounts = extract_amounts_from_line(next_line)
            for amount in next_amounts[-3:]:
                value = number_to_float(amount)
                if value is None:
                    continue
                score = best_line_score - 1
                if value > 0:
                    candidates.append((score, value, amount))

    if not candidates:
        return None

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return candidates[0][2]


def enrich_supplier_ice(result: dict, path: Path, max_pages: int) -> dict:
    if result.get("supplier_ice") not in (None, "", CLIENT_ICE):
        return result
    visible_text = extract_visible_text(path, max_pages=max_pages)
    fallback_ice = choose_supplier_ice_from_text(visible_text)
    if fallback_ice:
        result["supplier_ice"] = fallback_ice
    else:
        known_supplier_ice = choose_supplier_ice_from_known_suppliers(result.get("supplier_name", ""))
        result["supplier_ice"] = known_supplier_ice
    return result


def enrich_supplier_name(result: dict, path: Path, max_pages: int) -> dict:
    visible_text = extract_visible_text(path, max_pages=max_pages)
    if not visible_text:
        return result

    supplier_name = normalize_whitespace(result.get("supplier_name", ""))
    if is_tmpa_invoice(visible_text):
        result["supplier_name"] = "TANGER MED PORT AUTHORITY"
        return result

    if supplier_name and normalize_upper(supplier_name) != CLIENT_NAME:
        return result

    fallback_supplier = choose_supplier_name_from_text(visible_text)
    if fallback_supplier:
        result["supplier_name"] = fallback_supplier
    elif normalize_upper(supplier_name) == CLIENT_NAME and detect_tanger_alliance_as_customer(visible_text):
        result["supplier_name"] = ""
    return result


def enrich_invoice_date(result: dict, path: Path, max_pages: int) -> dict:
    if result.get("invoice_date"):
        return result
    visible_text = extract_visible_text(path, max_pages=max_pages)
    fallback_date = choose_invoice_date_from_text(visible_text)
    if fallback_date:
        result["invoice_date"] = fallback_date
    return result


def enrich_amount(result: dict, path: Path, max_pages: int) -> dict:
    text = extract_amount_fallback_text(path, max_pages=max_pages)
    fallback_amount = choose_amount_from_text(text)
    if not fallback_amount:
        return result

    current_value = number_to_float(result.get("amount", ""))
    fallback_value = number_to_float(fallback_amount)
    if fallback_value is None:
        return result

    if current_value is None or fallback_value > current_value * 1.2 or current_value == 0:
        result["amount"] = normalize_number(fallback_amount)
    return result


def is_bcss_invoice(text: str) -> bool:
    folded = fold_text(text)
    return (
        "BESSINDUSTRIE" in folded
        or "BCSS" in folded
        or "001431509000071" in folded
    )


def enrich_bcss_fields(result: dict, path: Path, max_pages: int) -> dict:
    visible_text = extract_visible_text(path, max_pages=max_pages)
    if not visible_text or not is_bcss_invoice(visible_text):
        return result

    result["supplier_name"] = "BCSS"
    result["supplier_ice"] = "001431509000071"

    match = re.search(r"Facture\s*:?\s*([0-9]+/[0-9]+/[0-9]{4})", visible_text, re.IGNORECASE)
    if match:
        result["invoice_number"] = match.group(1)

    amount_matches = re.findall(
        r"(?:Montant\s+total|Total\s+HT)\s+((?:\d{1,3}(?:[ .]\d{3})+|\d+)[.,]\d{2})",
        visible_text,
        re.IGNORECASE,
    )
    if amount_matches:
        result["amount"] = normalize_number(amount_matches[-1])

    folded = fold_text(visible_text)
    if " EURO" in folded or " EUR" in folded or " €" in visible_text:
        result["currency"] = "EUR"
    elif " MAD" in folded or " DHS" in folded or " DIRHAM" in folded:
        result["currency"] = "MAD"

    return result


def enrich_tmpa_fields(result: dict, path: Path, max_pages: int) -> dict:
    visible_text = extract_visible_text(path, max_pages=max_pages)
    if not visible_text or not is_tmpa_invoice(visible_text):
        return result

    result["supplier_name"] = "TANGER MED PORT AUTHORITY"
    result["supplier_ice"] = "000050602000088"

    lines = [normalize_whitespace(line) for line in visible_text.splitlines() if normalize_whitespace(line)]
    for index, line in enumerate(lines):
        folded = fold_text(line)
        if "PIECE" in folded and "DATE" in folded and "CODE CLIENT" in folded and index + 1 < len(lines):
            value_line = lines[index + 1]
            number_match = re.search(r"\b(\d{6,20})\b", value_line)
            if number_match:
                result["invoice_number"] = number_match.group(1)
            date_match = extract_date_candidates_from_line(value_line)
            for raw_date in date_match:
                parsed = parse_date(raw_date)
                if parsed:
                    result["invoice_date"] = parsed
                    break
            break

    fallback_date = choose_invoice_date_from_text(visible_text)
    if fallback_date and not result.get("invoice_date"):
        result["invoice_date"] = fallback_date

    currency = normalize_upper(str(result.get("currency", "")))
    if not currency:
        folded = fold_text(visible_text)
        if any(token in f" {folded} " for token in (" MAD ", " DIRHAM ", " DHS ")):
            result["currency"] = "MAD"

    return result


def build_quant_config(bits: int) -> BitsAndBytesConfig | None:
    if bits == 4:
        return BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )
    if bits == 8:
        return BitsAndBytesConfig(load_in_8bit=True)
    return None


@lru_cache(maxsize=4)
def load_model_and_processor(model_id: str, quant_bits: int):
    quant_config = build_quant_config(quant_bits)
    model_kwargs = {
        "device_map": "auto",
        "torch_dtype": torch.float16 if torch.cuda.is_available() else torch.float32,
        "low_cpu_mem_usage": True,
    }
    if quant_config is not None:
        model_kwargs["quantization_config"] = quant_config

    try:
        model = Qwen2_5_VLForConditionalGeneration.from_pretrained(model_id, **model_kwargs)
    except Exception:
        if quant_config is not None:
            fallback_kwargs = {
                "device_map": "auto",
                "torch_dtype": torch.float16 if torch.cuda.is_available() else torch.float32,
                "low_cpu_mem_usage": True,
            }
            model = Qwen2_5_VLForConditionalGeneration.from_pretrained(model_id, **fallback_kwargs)
        else:
            raise

    processor = AutoProcessor.from_pretrained(model_id)
    return model, processor


def build_messages(images: Iterable[Image.Image]) -> list[dict]:
    content = []
    for image in images:
        content.append({"type": "image", "image": image})
    content.append({"type": "text", "text": PROMPT})
    return [{"role": "user", "content": content}]


def generate_invoice_json(path: Path, model_id: str, max_pages: int, quant_bits: int) -> dict:
    images = load_images(path, max_pages=max_pages)
    model, processor = load_model_and_processor(model_id, quant_bits)
    messages = build_messages(images)
    prompt_text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = processor(text=[prompt_text], images=images, padding=True, return_tensors="pt")
    inputs = {name: tensor.to(model.device) if hasattr(tensor, "to") else tensor for name, tensor in inputs.items()}

    try:
        with torch.inference_mode():
            generated = model.generate(
                **inputs,
                max_new_tokens=220,
                do_sample=False,
                repetition_penalty=1.05,
            )
    except torch.OutOfMemoryError as exc:
        raise SystemExit(
            "CUDA out of memory while running Qwen-VL. Retry with fewer pages, for example --max-pages 2."
        ) from exc

    generated_trimmed = [
        output_ids[len(input_ids) :]
        for input_ids, output_ids in zip(inputs["input_ids"], generated)
    ]
    text = processor.batch_decode(
        generated_trimmed,
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )[0]
    result = extract_first_json_block(text)
    result = enrich_supplier_name(result, path=path, max_pages=max_pages)
    result = enrich_invoice_date(result, path=path, max_pages=max_pages)
    result = enrich_supplier_ice(result, path=path, max_pages=max_pages)
    result = enrich_amount(result, path=path, max_pages=max_pages)
    result = enrich_tmpa_fields(result, path=path, max_pages=max_pages)
    result = enrich_bcss_fields(result, path=path, max_pages=max_pages)
    return result


def save_output(result: dict, input_path: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{input_path.stem}.json"
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def maybe_prompt_for_path(value: str) -> str:
    cleaned = normalize_input_path(value)
    if cleaned:
        return cleaned
    return normalize_input_path(input("Entrez le chemin de la facture : "))


def run_extraction_cli() -> None:
    parser = argparse.ArgumentParser(description="Extract invoice fields with Qwen2.5-VL.")
    parser.add_argument("input_path", nargs="?", help="Path to the invoice PDF or image.")
    parser.add_argument("--model", default=DEFAULT_MODEL_ID, help="Hugging Face model id or local model path.")
    parser.add_argument("--max-pages", type=int, default=4, help="Maximum number of PDF pages to render.")
    parser.add_argument("--quant-bits", type=int, choices=(4, 8, 16), default=4, help="Quantization level to use.")
    parser.add_argument("--output-dir", help="Optional directory where the JSON file will be saved.")
    args = parser.parse_args()

    input_value = maybe_prompt_for_path(args.input_path or "")
    if not input_value:
        raise SystemExit("Aucun chemin fourni.")

    input_path = Path(input_value).expanduser().resolve()
    if not input_path.exists():
        raise SystemExit(f"Fichier introuvable : {input_path}")

    quant_bits = args.quant_bits
    if quant_bits == 16:
        quant_bits = 0

    result = generate_invoice_json(
        input_path,
        model_id=args.model,
        max_pages=max(1, args.max_pages),
        quant_bits=quant_bits,
    )

    if args.output_dir:
        save_output(result, input_path, Path(args.output_dir).expanduser().resolve())

    print(json.dumps(result, ensure_ascii=False, indent=2))


def print_json_error(message: str) -> None:
    print(json.dumps({"error": message}, ensure_ascii=False, indent=2))


def main() -> None:
    try:
        run_extraction_cli()
    except SystemExit as exc:
        if exc.code in (None, 0):
            raise
        if isinstance(exc.code, str) and exc.code.strip():
            print_json_error(exc.code.strip())
        else:
            print_json_error("Erreur pendant l'extraction.")
        raise SystemExit(1) from None
    except Exception as exc:
        print_json_error(f"{type(exc).__name__}: {exc}")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
