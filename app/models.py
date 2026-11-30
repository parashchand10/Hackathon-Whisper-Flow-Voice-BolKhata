import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "bolkhata.db"

SEED_CREDITS = [
    ("Ramesh Kumar", 2200, "udhaar", "2kg Basmati Chawal, 1kg Toor Dal", "Ramesh Kumar ke 2200 udhaar", "seed-c1"),
    ("Ramesh Kumar", 1500, "jama", "Cash payment received", "Ramesh Kumar ne 1500 jama kiye", "seed-c2"),
    ("Anil Gupta", 1200, "udhaar", "Mustard Oil 1L, Sugar 5kg", "Anil Gupta ke 1200 udhaar", "seed-c3"),
    ("Anil Gupta", 500, "jama", "UPI jama", "Anil Gupta ne 500 jama kiye", "seed-c4"),
    ("Vikram Singh", 750, "udhaar", "Aata 10kg, Tata Salt", "Vikram Singh ke 750 udhaar", "seed-c5"),
    ("Deepak Joshi", 540, "udhaar", "Tea Gold, Biscuits", "Deepak Joshi ke 540 udhaar", "seed-c6"),
    ("Meena Devi", 410, "udhaar", "Dal, Besan, Butter", "Meena Devi ke 410 udhaar", "seed-c7"),
    ("Suresh Verma", 620, "udhaar", "Kirana ration items", "Suresh Verma ke 620 udhaar", "seed-c8"),
    ("Suresh Verma", 300, "jama", "Cash jama", "Suresh Verma ne 300 jama kiye", "seed-c9"),
    ("Pooja Sharma", 290, "udhaar", "Soap, Butter, Salt", "Pooja Sharma ke 290 udhaar", "seed-c10"),
    ("Pooja Sharma", 290, "jama", "Full payment settled", "Pooja Sharma ne 290 jama kiye", "seed-c11"),
]

SEED_CASHBOOK = [
    (4200, "cash_sale", "Morning counter cash sale", "4200 cash sale hua", "seed-s1"),
    (2100, "upi_sale", "Morning UPI QR collection", "2100 UPI sale hua", "seed-s2"),
    (3150, "cash_sale", "Evening rush cash sale", "3150 cash sale hua", "seed-s3"),
    (1980, "upi_sale", "Evening UPI sales", "1980 UPI sale hua", "seed-s4"),
    (450, "kharcha", "Shop safai aur bijli", "450 safai kharcha", "seed-s5"),
    (200, "kharcha", "Delivery auto bhada", "200 auto kharcha", "seed-s6"),
]

SEED_STOCK = [
    ("Basmati Chawal", "kg", 38.0, 12.0, 85.0, 12.0),
    ("Toor Dal", "kg", 22.0, 8.0, 145.0, 8.0),
    ("Mustard Oil (1L)", "bottle", 0.0, 10.0, 155.0, 24.0),
    ("Cheeni (Sugar)", "kg", 11.0, 15.0, 44.0, 49.0),
    ("Aashirvaad Aata", "kg", 15.0, 20.0, 48.0, 45.0),
    ("Tata Tea Gold (500g)", "pkt", 5.0, 8.0, 265.0, 19.0),
    ("Surf Excel (1kg)", "pkt", 10.0, 6.0, 135.0, 20.0),
    ("Besan (1kg)", "kg", 15.0, 6.0, 78.0, 5.0),
]

SEED_REORDER = [
    ("Mustard Oil (1L)", "10 bottle (Out of stock)"),
    ("Cheeni (Sugar)", "15 kg (Low stock: 11 kg left)"),
    ("Aashirvaad Aata", "20 kg (Low stock: 15 kg left)"),
    ("Tata Tea Gold (500g)", "10 pkt (Low stock: 5 pkt left)"),
]


def get_conn():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "CREATE TABLE IF NOT EXISTS credit_book ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "customer_name TEXT NOT NULL, "
        "amount REAL NOT NULL DEFAULT 0, "
        "entry_type TEXT NOT NULL, "
        "items_note TEXT DEFAULT '', "
        "raw_speech TEXT DEFAULT '', "
        "client_tx_id TEXT DEFAULT '', "
        "created_at TEXT NOT NULL)"
    )

    cur.execute(
        "CREATE TABLE IF NOT EXISTS cashbook ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "amount REAL NOT NULL DEFAULT 0, "
        "record_type TEXT NOT NULL, "
        "note TEXT DEFAULT '', "
        "raw_speech TEXT DEFAULT '', "
        "client_tx_id TEXT DEFAULT '', "
        "created_at TEXT NOT NULL)"
    )

    cur.execute(
        "CREATE TABLE IF NOT EXISTS stock_items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "item_name TEXT UNIQUE NOT NULL, "
        "unit TEXT NOT NULL DEFAULT 'kg', "
        "current_qty REAL NOT NULL DEFAULT 0, "
        "low_stock_threshold REAL NOT NULL DEFAULT 5, "
        "unit_price REAL NOT NULL DEFAULT 0, "
        "total_sold REAL NOT NULL DEFAULT 0, "
        "updated_at TEXT NOT NULL)"
    )

    cur.execute(
        "CREATE TABLE IF NOT EXISTS reorder_items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "item_name TEXT NOT NULL, "
        "quantity_note TEXT DEFAULT '', "
        "status TEXT NOT NULL DEFAULT 'pending', "
        "created_at TEXT NOT NULL)"
    )

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if cur.execute("SELECT COUNT(*) FROM credit_book").fetchone()[0] == 0:
        for cust, amt, etype, note, speech, tx_id in SEED_CREDITS:
            cur.execute(
                "INSERT INTO credit_book (customer_name, amount, entry_type, items_note, raw_speech, client_tx_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (cust, amt, etype, note, speech, tx_id, now_str),
            )

    if cur.execute("SELECT COUNT(*) FROM cashbook").fetchone()[0] == 0:
        for amt, rtype, note, speech, tx_id in SEED_CASHBOOK:
            cur.execute(
                "INSERT INTO cashbook (amount, record_type, note, raw_speech, client_tx_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (amt, rtype, note, speech, tx_id, now_str),
            )

    if cur.execute("SELECT COUNT(*) FROM stock_items").fetchone()[0] == 0:
        for name, unit, qty, thresh, price, sold in SEED_STOCK:
            cur.execute(
                "INSERT INTO stock_items (item_name, unit, current_qty, low_stock_threshold, unit_price, total_sold, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (name, unit, qty, thresh, price, sold, now_str),
            )

    if cur.execute("SELECT COUNT(*) FROM reorder_items").fetchone()[0] == 0:
        for name, qnote in SEED_REORDER:
            cur.execute(
                "INSERT INTO reorder_items (item_name, quantity_note, status, created_at) VALUES (?, ?, 'pending', ?)",
                (name, qnote, now_str),
            )

    conn.commit()
    cur.close()
    conn.close()


def _fmt_num(val):
    num = float(val or 0)
    return int(num) if num.is_integer() else round(num, 2)


class LedgerModel:
    @staticmethod
    def get_all_customers():
        conn = get_conn()
        cur = conn.cursor()
        rows = cur.execute("SELECT DISTINCT customer_name FROM credit_book ORDER BY customer_name").fetchall()
        cur.close()
        conn.close()
        return [r["customer_name"] for r in rows]

    @staticmethod
    def lookup_stock_item(query):
        q = (query or "").strip().lower()
        if not q:
            return None
        conn = get_conn()
        cur = conn.cursor()
        row = cur.execute("SELECT * FROM stock_items WHERE LOWER(item_name) = ?", (q,)).fetchone()
        if not row:
            row = cur.execute("SELECT * FROM stock_items WHERE LOWER(item_name) LIKE ?", ("%" + q + "%",)).fetchone()
        cur.close()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def add_credit_entry(customer_name, amount, entry_type, items_note="", raw_speech="", client_tx_id=""):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        amt = _fmt_num(amount)
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO credit_book (customer_name, amount, entry_type, items_note, raw_speech, client_tx_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (customer_name.strip(), amt, entry_type, items_note, raw_speech, client_tx_id, now_str),
        )
        conn.commit()
        cur.close()
        conn.close()

    @staticmethod
    def add_cashbook_entry(amount, record_type, note="", raw_speech="", client_tx_id=""):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        amt = _fmt_num(amount)
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO cashbook (amount, record_type, note, raw_speech, client_tx_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (amt, record_type, note, raw_speech, client_tx_id, now_str),
        )
        conn.commit()
        cur.close()
        conn.close()

    @staticmethod
    def upsert_stock(item_name, unit="kg", qty=0.0, unit_price=0.0, low_stock_threshold=None):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_name = item_name.strip()
        clean_unit = (unit or "kg").strip()
        add_qty = float(qty or 0)
        price = float(unit_price or 0)
        thresh = float(low_stock_threshold if low_stock_threshold is not None else max(5.0, add_qty * 0.25))

        conn = get_conn()
        cur = conn.cursor()
        existing = cur.execute("SELECT * FROM stock_items WHERE LOWER(item_name) = LOWER(?)", (clean_name,)).fetchone()
        if existing:
            new_qty = max(0.0, float(existing["current_qty"] or 0) + add_qty)
            new_price = price if price > 0 else float(existing["unit_price"] or 0)
            new_thresh = float(low_stock_threshold) if low_stock_threshold is not None else float(existing["low_stock_threshold"] or thresh)
            cur.execute(
                "UPDATE stock_items SET current_qty = ?, unit = ?, unit_price = ?, low_stock_threshold = ?, updated_at = ? WHERE id = ?",
                (_fmt_num(new_qty), existing["unit"] or clean_unit, _fmt_num(new_price), _fmt_num(new_thresh), now_str, existing["id"]),
            )
            final_qty = _fmt_num(new_qty)
            final_name = existing["item_name"]
            final_unit = existing["unit"] or clean_unit
        else:
            final_qty = _fmt_num(max(0.0, add_qty))
            cur.execute(
                "INSERT INTO stock_items (item_name, unit, current_qty, low_stock_threshold, unit_price, total_sold, updated_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
                (clean_name, clean_unit, final_qty, _fmt_num(thresh), _fmt_num(price), now_str),
            )
            final_name = clean_name
            final_unit = clean_unit

        conn.commit()
        cur.close()
        conn.close()
        return {"item_name": final_name, "unit": final_unit, "current_qty": final_qty}

    @staticmethod
    def add_reorder_item(item_name, quantity_note=""):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_name = item_name.strip()
        conn = get_conn()
        cur = conn.cursor()
        existing = cur.execute(
            "SELECT id, quantity_note FROM reorder_items WHERE LOWER(item_name) = LOWER(?) AND status = 'pending'",
            (clean_name,),
        ).fetchone()
        if existing:
            merged_note = quantity_note or existing["quantity_note"]
            cur.execute("UPDATE reorder_items SET quantity_note = ?, created_at = ? WHERE id = ?", (merged_note, now_str, existing["id"]))
        else:
            cur.execute(
                "INSERT INTO reorder_items (item_name, quantity_note, status, created_at) VALUES (?, ?, 'pending', ?)",
                (clean_name, quantity_note or "Restock needed", now_str),
            )
        conn.commit()
        cur.close()
        conn.close()

    @staticmethod
    def mark_reorder_done(item_id):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        cur = conn.cursor()
        row = cur.execute("SELECT * FROM reorder_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            cur.close()
            conn.close()
            return None

        item_name = row["item_name"]
        cur.execute("UPDATE reorder_items SET status = 'ordered', created_at = ? WHERE id = ?", (now_str, item_id))

        stock_row = cur.execute(
            "SELECT * FROM stock_items WHERE LOWER(item_name) = LOWER(?) OR LOWER(item_name) LIKE ?",
            (item_name.lower(), "%" + item_name.lower() + "%"),
        ).fetchone()
        restocked_msg = ""
        if stock_row:
            add_q = 10.0
            new_q = _fmt_num(float(stock_row["current_qty"] or 0) + add_q)
            cur.execute("UPDATE stock_items SET current_qty = ?, updated_at = ? WHERE id = ?", (new_q, now_str, stock_row["id"]))
            restocked_msg = " Stock mein +" + str(_fmt_num(add_q)) + " " + str(stock_row["unit"]) + " add ho gaya (ab " + str(new_q) + " " + str(stock_row["unit"]) + ")."

        conn.commit()
        cur.close()
        conn.close()
        return {"item_name": item_name, "restocked_msg": restocked_msg}

    @staticmethod
    def create_parchi_bill(customer_name, items, payment_mode="udhaar", raw_speech="", client_tx_id=""):
        now_dt = datetime.now()
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        date_str = now_dt.strftime("%d %b %Y, %I:%M %p")
        bill_no = "BK-" + now_dt.strftime("%H%M%S")
        clean_customer = (customer_name or "Customer").strip()
        mode = payment_mode if payment_mode in ("udhaar", "cash_sale", "upi_sale") else "udhaar"

        conn = get_conn()
        cur = conn.cursor()

        try:
            bill_lines = []
            grand_total = 0.0
            low_stock_alerts = []

            for raw_it in items:
                raw_name = (raw_it.get("item_name") or "").strip()
                if not raw_name:
                    continue
                qty = float(raw_it.get("qty") or 1)
                if qty <= 0:
                    qty = 1.0
                unit = (raw_it.get("unit") or "kg").strip()
                rate = float(raw_it.get("unit_price") or 0)

                stock_row = cur.execute(
                    "SELECT * FROM stock_items WHERE LOWER(item_name) = LOWER(?) OR LOWER(item_name) LIKE ?",
                    (raw_name.lower(), "%" + raw_name.lower() + "%"),
                ).fetchone()

                item_label = raw_name
                rem_qty = None
                is_low = False

                if stock_row:
                    item_label = stock_row["item_name"]
                    unit = stock_row["unit"] or unit
                    avail = float(stock_row["current_qty"] or 0)
                    if avail <= 0:
                        raise ValueError(item_label + " stock mein khatam hai (0 " + unit + ").")
                    if qty > avail:
                        raise ValueError(item_label + " sirf " + str(_fmt_num(avail)) + " " + unit + " stock mein bacha hai.")
                    if rate <= 0:
                        rate = float(stock_row["unit_price"] or 0)

                    rem_qty = _fmt_num(max(0.0, avail - qty))
                    new_sold = _fmt_num(float(stock_row["total_sold"] or 0) + qty)
                    cur.execute(
                        "UPDATE stock_items SET current_qty = ?, total_sold = ?, updated_at = ? WHERE id = ?",
                        (rem_qty, new_sold, now_str, stock_row["id"]),
                    )

                    thresh = float(stock_row["low_stock_threshold"] or 5)
                    if float(rem_qty) <= thresh:
                        is_low = True
                        if float(rem_qty) <= 0:
                            alert_txt = item_label + " khatam (" + str(rem_qty) + " " + unit + " bacha)"
                        else:
                            alert_txt = item_label + " (" + str(rem_qty) + " " + unit + " bacha)"
                        low_stock_alerts.append(alert_txt)
                        existing_ro = cur.execute(
                            "SELECT id FROM reorder_items WHERE LOWER(item_name) = LOWER(?) AND status = 'pending'",
                            (item_label.lower(),),
                        ).fetchone()
                        if not existing_ro:
                            cur.execute(
                                "INSERT INTO reorder_items (item_name, quantity_note, status, created_at) VALUES (?, ?, 'pending', ?)",
                                (item_label, "10 " + unit + " (Low stock: " + str(rem_qty) + " " + unit + " left)", now_str),
                            )

                line_total = _fmt_num(qty * rate)
                grand_total += float(line_total)
                bill_lines.append({
                    "item_name": item_label,
                    "qty": _fmt_num(qty),
                    "unit": unit,
                    "rate": _fmt_num(rate),
                    "total": line_total,
                    "remaining_qty": rem_qty,
                    "is_low": is_low,
                })

            final_total = _fmt_num(grand_total)
            summary_items = ", ".join(str(x["qty"]) + str(x["unit"]) + " " + str(x["item_name"]) for x in bill_lines)

            if mode == "udhaar":
                cur.execute(
                    "INSERT INTO credit_book (customer_name, amount, entry_type, items_note, raw_speech, client_tx_id, created_at) VALUES (?, ?, 'udhaar', ?, ?, ?, ?)",
                    (clean_customer, final_total, "Parchi " + bill_no + ": " + summary_items, raw_speech or ("Parchi for " + clean_customer), client_tx_id, now_str),
                )
            elif mode == "cash_sale":
                cur.execute(
                    "INSERT INTO cashbook (amount, record_type, note, raw_speech, client_tx_id, created_at) VALUES (?, 'cash_sale', ?, ?, ?, ?)",
                    (final_total, "Bill (" + clean_customer + "): " + summary_items, raw_speech or ("Cash parchi " + clean_customer), client_tx_id, now_str),
                )
            else:
                cur.execute(
                    "INSERT INTO cashbook (amount, record_type, note, raw_speech, client_tx_id, created_at) VALUES (?, 'upi_sale', ?, ?, ?, ?)",
                    (final_total, "Bill (" + clean_customer + "): " + summary_items, raw_speech or ("UPI parchi " + clean_customer), client_tx_id, now_str),
                )

            conn.commit()
        except Exception:
            conn.rollback()
            cur.close()
            conn.close()
            raise

        cur.close()
        conn.close()

        nl = chr(10)
        net_due = LedgerModel.get_customer_net_due(clean_customer)
        lines_txt = nl.join(
            str(i + 1) + ". " + str(it["item_name"]) + " - " + str(it["qty"]) + " " + str(it["unit"]) + " x Rs." + str(it["rate"]) + " = Rs." + str(it["total"])
            for i, it in enumerate(bill_lines)
        )
        pay_line = (
            "Mode: Udhaar | Total Baaki Due: Rs." + str(net_due)
            if mode == "udhaar"
            else ("Mode: " + ("Paid Cash" if mode == "cash_sale" else "Paid UPI"))
        )
        formatted_text = (
            "*BOLKHATA KIRANA STORE*" + nl
            + "Parchi: " + bill_no + " | " + date_str + nl
            + "Customer: " + clean_customer + nl
            + "--------------------" + nl
            + lines_txt + nl
            + "--------------------" + nl
            + "*Total: Rs." + str(final_total) + "*" + nl
            + pay_line
        )

        return {
            "bill_no": bill_no,
            "date_str": date_str,
            "customer_name": clean_customer,
            "payment_mode": mode,
            "items": bill_lines,
            "grand_total": final_total,
            "net_due": net_due,
            "low_stock_alerts": low_stock_alerts,
            "formatted_text": formatted_text,
        }

    @staticmethod
    def get_customer_net_due(customer_name):
        conn = get_conn()
        cur = conn.cursor()
        row = cur.execute(
            "SELECT COALESCE(SUM(CASE WHEN entry_type = 'udhaar' THEN amount ELSE 0 END), 0) - "
            "COALESCE(SUM(CASE WHEN entry_type = 'jama' THEN amount ELSE 0 END), 0) AS net_due "
            "FROM credit_book WHERE LOWER(customer_name) = LOWER(?)",
            (customer_name.strip(),),
        ).fetchone()
        cur.close()
        conn.close()
        return _fmt_num(row["net_due"] if row else 0)

    @staticmethod
    def undo_by_tx_id(client_tx_id):
        if not client_tx_id:
            return False
        conn = get_conn()
        cur = conn.cursor()
        c1 = cur.execute("DELETE FROM credit_book WHERE client_tx_id = ?", (client_tx_id,)).rowcount
        c2 = cur.execute("DELETE FROM cashbook WHERE client_tx_id = ?", (client_tx_id,)).rowcount
        conn.commit()
        cur.close()
        conn.close()
        return (c1 + c2) > 0

    @staticmethod
    def get_dashboard_data():
        conn = get_conn()
        cur = conn.cursor()

        cust_rows = cur.execute(
            "SELECT customer_name, "
            "COALESCE(SUM(CASE WHEN entry_type = 'udhaar' THEN amount ELSE 0 END), 0) AS total_udhaar, "
            "COALESCE(SUM(CASE WHEN entry_type = 'jama' THEN amount ELSE 0 END), 0) AS total_jama, "
            "COALESCE(SUM(CASE WHEN entry_type = 'udhaar' THEN amount ELSE 0 END), 0) - "
            "COALESCE(SUM(CASE WHEN entry_type = 'jama' THEN amount ELSE 0 END), 0) AS net_due "
            "FROM credit_book GROUP BY customer_name ORDER BY net_due DESC, customer_name ASC"
        ).fetchall()

        credit_hist = cur.execute("SELECT * FROM credit_book ORDER BY id DESC LIMIT 30").fetchall()
        sales_hist = cur.execute("SELECT * FROM cashbook ORDER BY id DESC LIMIT 40").fetchall()

        totals_row = cur.execute(
            "SELECT COALESCE(SUM(CASE WHEN record_type = 'cash_sale' THEN amount ELSE 0 END), 0) AS cash_total, "
            "COALESCE(SUM(CASE WHEN record_type = 'upi_sale' THEN amount ELSE 0 END), 0) AS upi_total, "
            "COALESCE(SUM(CASE WHEN record_type = 'kharcha' THEN amount ELSE 0 END), 0) AS kharcha_total "
            "FROM cashbook"
        ).fetchone()

        stock_rows = cur.execute("SELECT * FROM stock_items ORDER BY current_qty ASC, item_name ASC").fetchall()
        reorder_rows = cur.execute("SELECT * FROM reorder_items WHERE status = 'pending' ORDER BY id DESC").fetchall()

        cur.close()
        conn.close()

        cash_total = float(totals_row["cash_total"] or 0)
        upi_total = float(totals_row["upi_total"] or 0)
        kharcha_total = float(totals_row["kharcha_total"] or 0)
        net_drawer_cash = cash_total - kharcha_total

        return {
            "customer_balances": [
                {
                    "customer_name": r["customer_name"],
                    "total_udhaar": _fmt_num(r["total_udhaar"]),
                    "total_jama": _fmt_num(r["total_jama"]),
                    "net_due": _fmt_num(r["net_due"]),
                }
                for r in cust_rows
            ],
            "credit_history": [dict(r) for r in credit_hist],
            "sales_history": [dict(r) for r in sales_hist],
            "cashbook_totals": {
                "cash_total": _fmt_num(cash_total),
                "upi_total": _fmt_num(upi_total),
                "kharcha_total": _fmt_num(kharcha_total),
                "net_drawer_cash": _fmt_num(net_drawer_cash),
            },
            "stock_list": [dict(r) for r in stock_rows],
            "reorder_list": [dict(r) for r in reorder_rows],
        }
