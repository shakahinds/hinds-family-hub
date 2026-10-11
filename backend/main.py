"""
Hinds Family Hub API
====================
A REST API for the family dashboard.

Runs on:
- Local: SQLite database (family.db)
- Production: PostgreSQL via DATABASE_URL env var (Render)

Teaching points for the kids:
- Each endpoint is a "door" the frontend can use
- GET = read data, POST = create, PUT = update, DELETE = remove
"""

import hashlib
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

import database
import models

# ── App setup ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    yield

app = FastAPI(
    title="Hinds Family Hub",
    description="API for the family dashboard",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve dashboard at root ──
@app.get("/")
async def serve_dashboard():
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    with open(html_path, "r") as f:
        return HTMLResponse(content=f.read())


# ── Auth ──
@app.post("/api/auth/verify")
async def verify_pin(pin_data: models.PinVerify):
    """Verify a 4-digit PIN. Returns 200 if correct, 403 if wrong."""
    with database.get_db() as db:
        cursor = db.execute("SELECT pin_hash FROM pin WHERE id = 1")
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=500, detail="PIN not configured")
        submitted_hash = hashlib.sha256(pin_data.pin.encode()).hexdigest()
        if submitted_hash != row["pin_hash"]:
            raise HTTPException(status_code=403, detail="Wrong PIN")
    return {"ok": True, "message": "Parent mode unlocked!"}


# ── Groceries ──
@app.get("/api/groceries")
async def list_groceries():
    with database.get_db() as db:
        cursor = db.execute("SELECT * FROM groceries ORDER BY created_at DESC")
        rows = cursor.fetchall()
    return [{"id": r["id"], "name": r["name"], "checked": bool(r["checked"]), "created_at": str(r["created_at"])} for r in rows]


@app.post("/api/groceries")
async def add_grocery(item: models.GroceryItem):
    with database.get_db() as db:
        db.execute("INSERT INTO groceries (name, checked) VALUES (?, ?)", (item.name, int(item.checked)))
        new_id = db.cursor.lastrowid
        db.commit()
    return {"id": new_id, "name": item.name, "checked": item.checked}


@app.put("/api/groceries/{item_id}")
async def update_grocery(item_id: int, updates: models.GroceryUpdate):
    with database.get_db() as db:
        cursor = db.execute("UPDATE groceries SET checked = ? WHERE id = ?", (int(updates.checked), item_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Grocery item not found")
        db.commit()
    return {"ok": True}


@app.delete("/api/groceries/{item_id}")
async def delete_grocery(item_id: int):
    with database.get_db() as db:
        cursor = db.execute("DELETE FROM groceries WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Grocery item not found")
        db.commit()
    return {"ok": True}


# ── Piggy Banks ──
@app.get("/api/piggy")
async def list_piggy_banks():
    with database.get_db() as db:
        cursor = db.execute("SELECT * FROM piggy_banks")
        rows = cursor.fetchall()
    return [{"id": r["id"], "name": r["name"], "balance": float(r["balance"]), "interest_rate": float(r["interest_rate"])} for r in rows]


@app.post("/api/piggy/deposit")
async def deposit(deposit: models.PiggyDeposit):
    with database.get_db() as db:
        db.execute("UPDATE piggy_banks SET balance = balance + ? WHERE name = ?", (deposit.amount, deposit.name))
        if db.cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Piggy bank not found")
        row = db.execute("SELECT balance FROM piggy_banks WHERE name = ?", (deposit.name,)).fetchone()
        db.commit()
    return {"ok": True, "name": deposit.name, "balance": float(row["balance"])}


@app.post("/api/piggy/withdraw")
async def withdraw(withdraw: models.PiggyWithdraw):
    with database.get_db() as db:
        row = db.execute("SELECT balance FROM piggy_banks WHERE name = ?", (withdraw.name,)).fetchone()
        if not row or float(row["balance"]) < withdraw.amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        db.execute("UPDATE piggy_banks SET balance = balance - ? WHERE name = ?", (withdraw.amount, withdraw.name))
        new_balance = db.execute("SELECT balance FROM piggy_banks WHERE name = ?", (withdraw.name,)).fetchone()["balance"]
        db.commit()
    return {"ok": True, "name": withdraw.name, "balance": round(float(new_balance), 2)}


# ── Chores ──
@app.get("/api/chores")
async def list_chores():
    with database.get_db() as db:
        cursor = db.execute("SELECT * FROM chores")
        rows = cursor.fetchall()
    return [{"id": r["id"], "name": r["name"], "assigned_to": r.get("assigned_to"), "completed": bool(r["completed"]), "week": r.get("week")} for r in rows]


@app.post("/api/chores")
async def add_chore(chore: models.ChoreCreate):
    with database.get_db() as db:
        db.execute("INSERT INTO chores (name, assigned_to, week) VALUES (?, ?, ?)",
                   (chore.name, chore.assigned_to, chore.week))
        new_id = db.cursor.lastrowid
        db.commit()
    return {"id": new_id, "name": chore.name}


@app.put("/api/chores/{chore_id}")
async def update_chore(chore_id: int, updates: models.ChoreToggle):
    with database.get_db() as db:
        cursor = db.execute("UPDATE chores SET completed = ? WHERE id = ?", (int(updates.completed), chore_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Chore not found")
        db.commit()
    return {"ok": True}


# ── Vacation ──
@app.get("/api/vacation")
async def list_vacation():
    with database.get_db() as db:
        cursor = db.execute("SELECT * FROM vacation ORDER BY date")
        rows = cursor.fetchall()
    return [{"id": r["id"], "label": r["label"], "date": r["date"], "created_at": str(r["created_at"])} for r in rows]


@app.post("/api/vacation")
async def add_vacation(vacation: models.VacationCreate):
    with database.get_db() as db:
        db.execute("INSERT INTO vacation (label, date) VALUES (?, ?)",
                   (vacation.label, vacation.date))
        new_id = db.cursor.lastrowid
        db.commit()
    return {"id": new_id, "label": vacation.label, "date": vacation.date}


# ── Health ──
@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "Hinds Family Hub API",
        "version": "1.0.0",
        "db": "PostgreSQL" if database.USE_POSTGRES else "SQLite",
        "endpoints": [
            "GET  /api/groceries", "POST /api/groceries", "PUT  /api/groceries/{id}", "DEL  /api/groceries/{id}",
            "GET  /api/piggy", "POST /api/piggy/deposit", "POST /api/piggy/withdraw",
            "GET  /api/chores", "POST /api/chores",
            "GET  /api/vacation", "POST /api/vacation",
            "POST /api/auth/verify",
        ]
    }
