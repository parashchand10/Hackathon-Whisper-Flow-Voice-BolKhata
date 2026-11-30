import difflib
import os
import re
from fastapi import HTTPException
from app.models import LedgerModel

HINDI_DIGITS = {
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}

HINDI_NUM_WORDS = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5,
    "chhe": 6, "che": 6, "saat": 7, "sat": 7, "aath": 8, "ath": 8,
    "nau": 9, "no": 9, "das": 10, "bees": 20, "pachas": 50, "sau": 100,
    "hazaar": 1000, "hazar": 1000,
}


def normalize_digits(text: str) -> str:
    out = "".join(HINDI_DIGITS.get(ch, ch) for ch in (text or ""))
    for word, val in HINDI_NUM_WORDS.items():
        out = re.sub(rf"\b{word}\b", str(val), out, flags=re.IGNORECASE)
    return out


def match_customer_name(raw_name: str, confirmed_customer: str | None = None):
    if confirmed_customer and confirmed_customer.strip():
        return {"status": "matched", "customer": confirmed_customer.strip()}

    cleaned = re.sub(r"^(?:mr\.?|shri|ji)\s+", "", (raw_name or "").strip(), flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"\s+(?:ke|ki|ka|ne|ko|se|bhai|ji)$", "", cleaned, flags=re.IGNORECASE).strip()
    if not cleaned:
        return {"status": "missing"}

    existing = LedgerModel.get_all_customers()
    lower_map = {c.lower(): c for c in existing}
    if cleaned.lower() in lower_map:
        return {"status": "matched", "customer": lower_map[cleaned.lower()]}

    for c in existing:
        first_word = c.split()[0].lower()
        if cleaned.lower() == first_word and len(cleaned) >= 3:
            return {"status": "ambiguous", "options": [c], "typed": cleaned}

    close = difflib.get_close_matches(cleaned, existing, n=3, cutoff=0.65)
    if len(close) == 1:
        return {"status": "ambiguous", "options": close, "typed": cleaned}
    if len(close) > 1:
        return {"status": "ambiguous", "options": close, "typed": cleaned}

    title_name = " ".join(w.capitalize() for w in cleaned.split())
    return {"status": "matched", "customer": title_name}


def parse_parchi_items(text: str):
    cleaned = re.sub(
        r"^.*?(?:bill|parchi|slip)\s*(?:banao|bana\s*do|likho|ka)?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    cleaned = re.sub(r"\b(?:udhaar|cash|upi)\s+(?:par|mein|pe)\b.*$", "", cleaned, flags=re.IGNORECASE).strip()
    parts = re.split(r",|\band\b|\baur\b|\bplus\b", cleaned, flags=re.IGNORECASE)
    items = []

    for part in parts:
        seg = part.strip()
        if not seg:
            continue
        m = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:kg|kilo|kilogram|g|gm|gram|liter|litre|ltr|l|pkt|packet|packets|pcs|pc|piece|pieces|unit|units|box|boxes|bottle|bottles)?\s+([a-zA-Z0-9\s\(\)\.]+?)(?:\s+(?:at|@|rate|rs|rupaye|rupee|₹)\s*(\d+(?:\.\d+)?))?$",
            seg,
            flags=re.IGNORECASE,
        )
        if m:
            qty = float(m.group(1))
            u_match = re.search(
                r"\d+(?:\.\d+)?\s*(kg|kilo|kilogram|g|gm|gram|liter|litre|ltr|l|pkt|packet|packets|pcs|pc|piece|pieces|unit|units|box|boxes|bottle|bottles)",
                seg,
                flags=re.IGNORECASE,
            )
            raw_u = (u_match.group(1).lower() if u_match else "kg")
            unit_map = {"kilo": "kg", "kilogram": "kg", "gm": "g", "gram": "g", "litre": "L", "ltr": "L", "l": "L", "packet": "pkt", "packets": "pkt", "pc": "pcs", "piece": "pcs", "pieces": "pcs", "boxes": "box", "bottles": "bottle"}
            unit = unit_map.get(raw_u, raw_u)
            item_name = re.sub(r"\b(?:ka|ki|ke|wala|wali)\b", "", m.group(2), flags=re.IGNORECASE).strip()
            rate = float(m.group(3)) if m.group(3) else 0.0
            if item_name:
                items.append({"item_name": item_name, "qty": qty, "unit": unit, "unit_price": rate})
        else:
            words = seg.strip()
            if words and not words.isdigit():
                items.append({"item_name": words, "qty": 1.0, "unit": "pcs", "unit_price": 0.0})

    return items


def process_voice_command(text: str, client_tx_id: str = "", confirmed_customer: str | None = None):
    norm = normalize_digits((text or "").strip())
    if not norm:
        return {"status": "clarify", "question": "Kripya bolein ya likhein ki kya entry karni hai.", "options": [], "original_text": text}

    low = norm.lower()

    # 1. Parchi / Bill generation
    if any(k in low for k in ("parchi", "bill banao", "bill likho", "ka bill")):
        cust_m = re.search(r"([a-zA-Z\s]+?)\s+(?:ka|ki)\s+(?:bill|parchi)", norm, flags=re.IGNORECASE)
        raw_cust = cust_m.group(1).strip() if cust_m else (confirmed_customer or "Customer")
        cust_res = match_customer_name(raw_cust, confirmed_customer)
        customer_name = cust_res.get("customer", "Customer")
        items = parse_parchi_items(norm)
        if not items:
            return {"status": "clarify", "question": "Bill mein kaun-kaun se items aur kitni quantity add karni hai?", "options": [], "original_text": norm}
        pay_mode = "cash_sale" if "cash" in low else ("upi_sale" if "upi" in low else "udhaar")
        bill = LedgerModel.create_parchi_bill(customer_name, items, payment_mode=pay_mode, raw_speech=text, client_tx_id=client_tx_id)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"{customer_name} ki parchi {bill['bill_no']} ban gayi, total ₹{bill['grand_total']}.",
            "parchi_bill": bill,
            "whatsapp_preview": bill["formatted_text"],
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    # 2. Reorder list entry
    if any(k in low for k in ("reorder", "order karna", "mangwana", "supplier")):
        amt_m = re.search(r"(\d+(?:\.\d+)?)\s*([a-zA-Z]+)?", norm)
        q_note = f"{amt_m.group(1)} {amt_m.group(2) or 'units'}" if amt_m else "Restock needed"
        name_clean = re.sub(r"\b(?:reorder|order|karna|mangwana|mein|likho|add|karo)\b", "", norm, flags=re.IGNORECASE)
        name_clean = re.sub(r"\d+(?:\.\d+)?\s*(?:kg|kilo|pkt|packet|pcs|bottle|box|unit|units)?", "", name_clean, flags=re.IGNORECASE).strip(" -:")
        item_name = name_clean.title() or "Item"
        LedgerModel.add_reorder_item(item_name, q_note)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"{item_name} ({q_note}) reorder list mein add ho gaya.",
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    # 3. Stock addition
    if any(k in low for k in ("stock mein", "stock add", "maal aaya", "stock likho")):
        qty_m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|kilo|pkt|packet|pcs|bottle|box|unit|units)?", low)
        qty = float(qty_m.group(1)) if qty_m else 10.0
        unit = (qty_m.group(2) if qty_m and qty_m.group(2) else "kg")
        if unit == "kilo":
            unit = "kg"
        price_m = re.search(r"(?:rate|rupaye|rupee|₹)\s*(\d+(?:\.\d+)?)", low)
        price = float(price_m.group(1)) if price_m else 0.0
        name_part = re.sub(r"\b(?:stock|mein|add|karo|likho|maal|aaya|rate|rupaye|rupee)\b", "", norm, flags=re.IGNORECASE)
        name_part = re.sub(r"\d+(?:\.\d+)?\s*(?:kg|kilo|pkt|packet|pcs|bottle|box|unit|units|₹)?", "", name_part, flags=re.IGNORECASE).strip(" -:")
        item_name = name_part.title() or "Item"
        res_st = LedgerModel.upsert_stock(item_name, unit=unit, qty=qty, unit_price=price)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"Stock update ho gaya: {res_st['item_name']} (+{qty:g} {res_st['unit']}, total {res_st['current_qty']} {res_st['unit']}).",
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    # 4. Cashbook: Expense (Kharcha), UPI Sale, Cash Sale
    nums = [float(x) for x in re.findall(r"\b\d+(?:\.\d+)?\b", norm)]

    if any(k in low for k in ("kharcha", "expense", "bijli", "chai", "safai", "bhada")):
        amt = nums[0] if nums else 0.0
        if amt <= 0:
            return {"status": "clarify", "question": "Kharcha kitne rupaye ka hua?", "options": [], "original_text": norm}
        LedgerModel.add_cashbook_entry(amt, "kharcha", note=norm, raw_speech=text, client_tx_id=client_tx_id)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"₹{int(amt) if amt.is_integer() else amt} kharcha cashbook mein darj ho gaya.",
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    if "upi" in low and ("cash" in low or len(nums) >= 2):
        cash_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:cash|nagad)", low)
        upi_m = re.search(r"(\d+(?:\.\d+)?)\s*upi", low)
        cash_amt = float(cash_m.group(1)) if cash_m else (nums[0] if len(nums) >= 1 else 0.0)
        upi_amt = float(upi_m.group(1)) if upi_m else (nums[1] if len(nums) >= 2 else 0.0)
        if cash_amt > 0:
            LedgerModel.add_cashbook_entry(cash_amt, "cash_sale", note="Cash counter sale", raw_speech=text, client_tx_id=client_tx_id)
        if upi_amt > 0:
            LedgerModel.add_cashbook_entry(upi_amt, "upi_sale", note="UPI QR sale", raw_speech=text, client_tx_id=client_tx_id)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"Cash sale ₹{cash_amt:g} aur UPI sale ₹{upi_amt:g} cashbook mein save ho gaya.",
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    if "upi" in low:
        amt = nums[0] if nums else 0.0
        if amt <= 0:
            return {"status": "clarify", "question": "UPI sale kitne rupaye ka hua?", "options": [], "original_text": norm}
        LedgerModel.add_cashbook_entry(amt, "upi_sale", note=norm, raw_speech=text, client_tx_id=client_tx_id)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"UPI sale ₹{amt:g} cashbook mein darj ho gaya.",
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    if "cash sale" in low or "cash" in low and not any(k in low for k in ("udhaar", "jama")):
        amt = nums[0] if nums else 0.0
        if amt <= 0:
            return {"status": "clarify", "question": "Cash sale kitne rupaye ka hua?", "options": [], "original_text": norm}
        LedgerModel.add_cashbook_entry(amt, "cash_sale", note=norm, raw_speech=text, client_tx_id=client_tx_id)
        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": f"Cash sale ₹{amt:g} cashbook mein darj ho gaya.",
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    # 5. Udhaar / Jama credit entries
    is_jama = any(k in low for k in ("jama", "wapas", "diya", "diye", "paid", "clear"))
    is_udhaar = any(k in low for k in ("udhaar", "udhar", "baaki", "baki", "credit", "likh"))

    if is_jama or is_udhaar:
        amt = nums[0] if nums else 0.0
        if amt <= 0:
            return {"status": "clarify", "question": "Kitne rupaye ki entry karni hai?", "options": [], "original_text": norm}

        name_part = re.split(r"\b(?:ke|ki|ka|ne|ko|se|udhaar|udhar|jama|rupaye|rupee|likh|diya|diye|kiya|kiye)\b", norm, maxsplit=1, flags=re.IGNORECASE)[0].strip()
        cust_res = match_customer_name(name_part, confirmed_customer)

        if cust_res["status"] == "missing":
            return {"status": "clarify", "question": "Customer ka naam kya hai?", "options": [], "original_text": norm}
        if cust_res["status"] == "ambiguous":
            return {
                "status": "clarify",
                "question": f"'{cust_res['typed']}' ke liye kaunsa customer chunein?",
                "options": cust_res["options"],
                "original_text": norm,
            }

        customer_name = cust_res["customer"]
        etype = "jama" if is_jama else "udhaar"
        LedgerModel.add_credit_entry(customer_name, amt, etype, items_note=norm, raw_speech=text, client_tx_id=client_tx_id)
        net_due = LedgerModel.get_customer_net_due(customer_name)

        if etype == "jama":
            reply = f"{customer_name} ne ₹{amt:g} jama kiye. Ab baaki ₹{net_due}."
            wa_msg = f"Namaste {customer_name} ji, aapke ₹{amt:g} jama ho gaye hain. Ab baaki udhaar: ₹{net_due}. - BolKhata"
        else:
            reply = f"{customer_name} ke ₹{amt:g} udhaar darj. Kul baaki ₹{net_due}."
            wa_msg = f"Namaste {customer_name} ji, aaj ₹{amt:g} udhaar add hua hai. Kul baaki due: ₹{net_due}. - BolKhata"

        return {
            "status": "ok",
            "client_tx_id": client_tx_id,
            "spoken_reply": reply,
            "whatsapp_preview": wa_msg,
            "dashboard": LedgerModel.get_dashboard_data(),
        }

    return {
        "status": "clarify",
        "question": "Entry samajh nahi aayi. Kya ye Udhaar, Jama, Cash/UPI Sale, Kharcha, Stock, Reorder ya Parchi hai?",
        "options": ["Udhaar", "Jama", "Cash Sale", "Kharcha", "Parchi"],
        "original_text": norm,
    }


async def transcribe_audio_upload(file):
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(
            status_code=400,
            detail="GROQ_API_KEY is not set; use browser speech or type your command.",
        )
    raise HTTPException(status_code=501, detail="Audio transcription provider not configured in offline prototype.")
