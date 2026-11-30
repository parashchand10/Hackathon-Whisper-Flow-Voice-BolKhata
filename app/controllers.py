from typing import Any
from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel
from app.models import LedgerModel, init_db
from app.services import process_voice_command, transcribe_audio_upload

router = APIRouter(prefix="/api")

# Voice Text
class VoiceTextRequest(BaseModel):
    text: str
    client_tx_id: str = ""
    confirmed_customer: str | None = None

# Stock Add
class StockAddRequest(BaseModel):
    item_name: str
    unit: str = "kg"
    qty: float
    unit_price: float = 0.0
    low_stock_threshold: float | None = None

# Reorder Stock
class ReorderAddRequest(BaseModel):
    item_name: str
    quantity_note: str = ""


class ReorderDoneRequest(BaseModel):
    item_id: int

# Bill Create
class ParchiCreateRequest(BaseModel):
    customer_name: str = "Customer"
    items: list[dict[str, Any]]
    payment_mode: str = "udhaar"
    client_tx_id: str = ""


@router.get("/dashboard")
def get_dashboard():
    init_db()
    return LedgerModel.get_dashboard_data()


@router.post("/voice-text")
def voice_text(req: VoiceTextRequest):
    init_db()
    try:
        return process_voice_command(
            text=req.text,
            client_tx_id=req.client_tx_id,
            confirmed_customer=req.confirmed_customer,
        )
    except ValueError as e:
        return {
            "status": "clarify",
            "question": str(e),
            "options": [],
            "original_text": req.text,
        }


@router.post("/voice-audio")
async def voice_audio(
    file: UploadFile = File(...),
    client_tx_id: str = Form(""),
):
    init_db()
    transcript = await transcribe_audio_upload(file)
    return process_voice_command(text=transcript, client_tx_id=client_tx_id)


@router.post("/undo/{client_tx_id}")
def undo_entry(client_tx_id: str):
    init_db()
    removed = LedgerModel.undo_by_tx_id(client_tx_id)
    msg = "Aakhri entry wapas hata di gayi hai." if removed else "Hataney ke liye koi entry nahi mili."
    return {
        "status": "ok",
        "spoken_reply": msg,
        "dashboard": LedgerModel.get_dashboard_data(),
    }


@router.post("/stock/add")
def add_stock(req: StockAddRequest):
    init_db()
    res = LedgerModel.upsert_stock(
        item_name=req.item_name,
        unit=req.unit,
        qty=req.qty,
        unit_price=req.unit_price,
        low_stock_threshold=req.low_stock_threshold,
    )
    return {
        "status": "ok",
        "spoken_reply": f"Stock update ho gaya: {res['item_name']} (ab {res['current_qty']} {res['unit']}).",
        "dashboard": LedgerModel.get_dashboard_data(),
    }


@router.post("/reorder/add")
def add_reorder(req: ReorderAddRequest):
    init_db()
    LedgerModel.add_reorder_item(req.item_name, req.quantity_note)
    return {
        "status": "ok",
        "spoken_reply": f"{req.item_name} reorder list mein add ho gaya.",
        "dashboard": LedgerModel.get_dashboard_data(),
    }


@router.post("/reorder/done")
def mark_reorder_done(req: ReorderDoneRequest):
    init_db()
    done = LedgerModel.mark_reorder_done(req.item_id)
    if not done:
        return {
            "status": "ok",
            "spoken_reply": "Reorder item nahi mila.",
            "dashboard": LedgerModel.get_dashboard_data(),
        }
    return {
        "status": "ok",
        "spoken_reply": f"{done['item_name']} receive mark ho gaya.{done['restocked_msg']}",
        "dashboard": LedgerModel.get_dashboard_data(),
    }


@router.post("/parchi/create")
def create_parchi(req: ParchiCreateRequest):
    init_db()
    try:
        bill = LedgerModel.create_parchi_bill(
            customer_name=req.customer_name,
            items=req.items,
            payment_mode=req.payment_mode,
            client_tx_id=req.client_tx_id,
        )
        return {
            "status": "ok",
            "client_tx_id": req.client_tx_id,
            "spoken_reply": f"{bill['customer_name']} ki parchi {bill['bill_no']} ban gayi, total ₹{bill['grand_total']}.",
            "parchi_bill": bill,
            "whatsapp_preview": bill["formatted_text"],
            "dashboard": LedgerModel.get_dashboard_data(),
        }
    except ValueError as e:
        return {
            "status": "clarify",
            "question": str(e),
            "options": [],
            "original_text": "",
        }
