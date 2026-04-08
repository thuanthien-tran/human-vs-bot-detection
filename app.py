# -*- coding: utf-8 -*-
"""
FastAPI — Web Dashboard phân tích traffic (upload CSV, xác suất Bot, giải thích).
Chạy: uvicorn app:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from ml_engine import analyze_uploaded_csv, load_ml_bundle

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Human vs Bot — Traffic Analyzer",
    description="API phân tích CSV upload, trả về xác suất Bot + giải thích.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.on_event("startup")
def startup_event() -> None:
    """Preload mô hình để lỗi thiếu file hiện ngay khi khởi động."""
    try:
        load_ml_bundle()
    except FileNotFoundError:
        pass


@app.get("/", response_class=HTMLResponse, tags=["ui"])
def index_page() -> str:
    """Trả về trang Dashboard HTML."""
    html_path = BASE_DIR / "templates" / "index.html"
    if not html_path.is_file():
        return "<h1>Thiếu templates/index.html</h1>"
    return html_path.read_text(encoding="utf-8")


@app.post("/analyze", tags=["ml"])
async def analyze(
    file: UploadFile = File(...),
    model: str = Form("xgb"),
) -> dict:
    """
    Upload file CSV (cùng định dạng cột với dataset huấn luyện).
    Form field `model`: `xgb` (XGBoost) hoặc `rf` (Random Forest).

    Trả về: tổng quan, biểu đồ, danh sách nghi vấn, chi tiết từng dòng.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Thiếu tên file.")

    filename = file.filename
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Chỉ chấp nhận file .csv",
        )

    mk = (model or "xgb").strip().lower()
    if mk not in ("xgb", "rf"):
        raise HTTPException(
            status_code=400,
            detail="Tham số model phải là 'xgb' hoặc 'rf'.",
        )

    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Không đọc được file: {e}") from e

    if not content:
        raise HTTPException(status_code=400, detail="File rỗng.")

    try:
        result = analyze_uploaded_csv(content, filename, model_key=mk)
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý: {e}") from e

    return {"success": True, "data": result}


@app.get("/health", tags=["health"])
def health() -> dict:
    """Kiểm tra server và model đã load."""
    try:
        load_ml_bundle()
        ok = True
        msg = "OK"
    except Exception as e:
        ok = False
        msg = str(e)
    return {"status": "ok" if ok else "error", "model": msg}
