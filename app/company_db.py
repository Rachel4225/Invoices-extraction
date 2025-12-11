# app/company_db.py
import json, os, re, uuid, shutil
from datetime import date
from difflib import SequenceMatcher
from typing import Optional, Tuple
from json.decoder import JSONDecodeError

USE_RAPIDFUZZ = False
if USE_RAPIDFUZZ:
    from rapidfuzz import fuzz

LEGAL_SUFFIXES = [
    r"\binc\.?\b", r"\bltd\.?\b", r"\bco\.?,?\s*ltd\.?\b",
    r"\bcorp\.?\b", r"\bcorporation\b", r"\bllc\b", r"\bplc\b",
    r"有限责任公司", r"股份有限公司", r"有限公司", r"公司"
]

def _today() -> str:
    return date.today().isoformat()

def normalize_name(name: str) -> str:
    if not name:
        return ""
    s = name.strip().replace("\u3000", " ")
    s = re.sub(r"\s+", " ", s)
    low = s.lower()
    for suf in LEGAL_SUFFIXES:
        low = re.sub(suf, "", low, flags=re.I)
    low = re.sub(r"[\"'·•\.,，。/\\\(\)\[\]\{\}_\-]+", " ", low)
    low = re.sub(r"\s+", " ", low).strip()
    return low

def _sim(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if USE_RAPIDFUZZ:
        return fuzz.partial_ratio(a, b) / 100.0
    return SequenceMatcher(None, a, b).ratio()

def load_db(path: str) -> dict:
    if not os.path.exists(path):
        return {"version": 1, "companies": []}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (JSONDecodeError, OSError):
        # 文件空 / 损坏时自动重建
        return {"version": 1, "companies": []}

def save_db_atomic(path: str, data: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    shutil.move(tmp, path)

def _find_company_index(db: dict, name: str, threshold: float = 0.85):
    target = normalize_name(name)
    best_i, best_score = None, 0.0
    for i, c in enumerate(db["companies"]):
        cand = [c.get("canonical", "")] + c.get("aliases", [])
        for nm in cand:
            score = _sim(target, normalize_name(nm))
            if score > best_score:
                best_score, best_i = score, i
    if best_score >= threshold:
        return best_i, best_score
    return None, best_score

def upsert_company(db: dict, name: str, role: str | None = None,
                   email: str | None = None, tax_id: str | None = None,
                   address_hint: str | None = None, threshold: float = 0.85) -> dict | None:
    if not name or not name.strip():
        return None
    idx, _ = _find_company_index(db, name, threshold=threshold)
    today = _today()
    if idx is None:
        item = {
            "id": f"cmp_{uuid.uuid4().hex[:8]}",
            "canonical": name.strip(),
            "aliases": [],
            "domains": [],
            "tax_ids": [tax_id] if tax_id else [],
            "address_keywords": [address_hint] if address_hint else [],
            "roles": {"issuer": 0, "recipient": 0},
            "first_seen": today,
            "last_seen": today,
            "notes": ""
        }
        if role in ("issuer", "recipient"):
            item["roles"][role] += 1
        db["companies"].append(item)
        return item

    item = db["companies"][idx]
    nm = name.strip()
    if nm and nm != item.get("canonical") and nm not in item.get("aliases", []):
        item.setdefault("aliases", []).append(nm)
    if tax_id:
        s = set(item.get("tax_ids", [])); s.add(tax_id); item["tax_ids"] = sorted(s)
    if address_hint:
        s = set(item.get("address_keywords", [])); s.add(address_hint); item["address_keywords"] = sorted(s)
    if role in ("issuer", "recipient"):
        item.setdefault("roles", {"issuer":0,"recipient":0})
        item["roles"][role] = int(item["roles"].get(role, 0)) + 1
    item["last_seen"] = today
    return item

def update_from_invoice_json(db_path: str, invoice: dict):
    db = load_db(db_path)
    def g(d, *ks):
        cur = d
        for k in ks:
            cur = (cur or {}).get(k) if isinstance(cur, dict) else None
        return cur
    upsert_company(db, g(invoice,"issuer","name"),    role="issuer",
                   email=g(invoice,"issuer","email"),
                   tax_id=g(invoice,"issuer","tax_id"),
                   address_hint=g(invoice,"issuer","address"))
    upsert_company(db, g(invoice,"recipient","name"), role="recipient",
                   email=g(invoice,"recipient","email"),
                   tax_id=g(invoice,"recipient","tax_id"),
                   address_hint=g(invoice,"recipient","address"))
    save_db_atomic(db_path, db)
