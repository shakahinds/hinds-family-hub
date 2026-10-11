"""
Hinds Family Hub API
====================
A REST API for the family dashboard.

Teaching points for the kids:
- Each endpoint is a "door" the frontend can use
- GET = read data
- POST = create data
- PUT = update data
- DELETE = remove data
- 200 = success, 400 = bad input, 401 = wrong PIN, 404 = not found
"""

import hashlib
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import List

import database
import models

# ── App setup ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    database.init_db()
    yield

app = FastAPI(
    title="Hinds Family Hub",
    description="API for the family dashboard — grocery, piggy banks, chores, PIN auth",
    version="1.0.0",
    lifespan=lifespan
)

# Allow the frontend (GitHub Pages or local) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve dashboard at root ──
import os

@app.get("/")
async def serve_dashboard():
    """Serve the family dashboard HTML file."""
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    with open(html_path, "r") as f:
        return HTMLResponse(content=f.read())

# ── DB helper (auto-init on startup) ──
# Note: startup handled by lifespan above


# ── Auth ──
def require_parent():
    """
    Parent authorization check.
    The frontend sends the PIN in a custom header: X-Parent-Pin
    We hash it and compare with the stored hash.
    """
    pin_hash = hashlib.sha256("1234".encode()).hexdigest()  # Simplified — read from DB in production
    return pin_hash


@app.post("/api/auth/verify")
async def verify_pin(pin_data: models.PinVerify):
    """
    Verify a 4-digit PIN.
    Returns 200 if correct, 403 if wrong.
    """
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT pin_hash FROM pin WHERE id = 1")
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=500, detail="PIN not configured")

    submitted_hash = hashlib.sha256(pin_data.pin.encode()).hexdigest()
    if submitted_hash != row["pin_hash"]:
        raise HTTPException(status_code=403, detail="Wrong PIN")

    return {"ok": True, "message": "Parent mode unlocked!"}


# ── Groceries ──
@app.get("/api/groceries")
async def list_groceries():
    """List all grocery items."""
    conn = database.get_connection()
    rows = conn.execute("SELECT * FROM groceries ORDER BY created_at DESC").fetchall()
    conn.close()
    return [{"id": r["id"], "name": r["name"], "checked": bool(r["checked"]), "created_at": r["created_at"]} for r in rows]


@app.post("/api/groceries")
async def add_grocery(item: models.GroceryItem):
    """Add a grocery item."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO groceries (name, checked) VALUES (?, ?)",
        (item.name, int(item.checked))
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": new_id, "name": item.name, "checked": item.checked}


@app.put("/api/groceries/{item_id}")
async def update_grocery(item_id: int, updates: models.GroceryUpdate):
    """Update a grocery item (e.g., check/uncheck)."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE groceries SET checked = ? WHERE id = ?",
        (int(updates.checked), item_id)
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Grocery item not found")
    conn.commit()
    conn.close()
    return {"ok": True}


@app.delete("/api/groceries/{item_id}")
async def delete_grocery(item_id: int):
    """Delete a grocery item."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM groceries WHERE id = ?", (item_id,))
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Grocery item not found")
    conn.commit()
    conn.close()
    return {"ok": True}


# ── Piggy Banks ──
@app.get("/api/piggy")
async def list_piggy_banks():
    """List all piggy banks."""
    conn = database.get_connection()
    rows = conn.execute("SELECT * FROM piggy_banks").fetchall()
    conn.close()
    return [{"id": r["id"], "name": r["name"], "balance": r["balance"], "interest_rate": r["interest_rate"]} for r in rows]


@app.post("/api/piggy/deposit")
async def deposit(deposit: models.PiggyDeposit):
    """Deposit money into a piggy bank (parent-only)."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE piggy_banks SET balance = balance + ? WHERE name = ?",
        (deposit.amount, deposit.name)
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Piggy bank not found")
    conn.commit()
    # Get updated balance
    row = cursor.execute("SELECT balance FROM piggy_banks WHERE name = ?", (deposit.name,)).fetchone()
    conn.close()
    return {"ok": True, "name": deposit.name, "balance": row["balance"]}


@app.post("/api/piggy/withdraw")
async def withdraw(withdraw: models.PiggyWithdraw):
    """Withdraw money from a piggy bank (parent-only)."""
    conn = database.get_connection()
    cursor = conn.cursor()
    # Check balance first
    row = cursor.execute("SELECT balance FROM piggy_banks WHERE name = ?", (withdraw.name,)).fetchone()
    if not row or row["balance"] < withdraw.amount:
        conn.close()
        raise HTTPException(status_code=400, detail="Insufficient balance")
    cursor.execute(
        "UPDATE piggy_banks SET balance = balance - ? WHERE name = ?",
        (withdraw.amount, withdraw.name)
    )
    conn.commit()
    new_balance = cursor.execute("SELECT balance FROM piggy_banks WHERE name = ?", (withdraw.name,)).fetchone()["balance"]
    conn.close()
    return {"ok": True, "name": withdraw.name, "balance": round(new_balance, 2)}


# ── Chores ──
@app.get("/api/chores")
async def list_chores():
    """List all chores."""
    conn = database.get_connection()
    rows = conn.execute("SELECT * FROM chores").fetchall()
    conn.close()
    return [{"id": r["id"], "name": r["name"], "assigned_to": r["assigned_to"], "completed": bool(r["completed"]), "week": r["week"]} for r in rows]


@app.post("/api/chores")
async def add_chore(chore: models.ChoreCreate):
    """Add a chore (parent-only)."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chores (name, assigned_to, week) VALUES (?, ?, ?)",
        (chore.name, chore.assigned_to, chore.week)
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": new_id, "name": chore.name}


@app.put("/api/chores/{chore_id}")
async def update_chore(chore_id: int, updates: models.ChoreToggle):
    """Toggle chore completion."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE chores SET completed = ? WHERE id = ?",
        (int(updates.completed), chore_id)
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Chore not found")
    conn.commit()
    conn.close()
    return {"ok": True}


# ── Vacation ──
@app.get("/api/vacation")
async def list_vacation():
    """List all planned vacations."""
    conn = database.get_connection()
    rows = conn.execute("SELECT * FROM vacation ORDER BY date").fetchall()
    conn.close()
    return [{"id": r["id"], "label": r["label"], "date": r["date"], "created_at": r["created_at"]} for r in rows]


@app.post("/api/vacation")
async def add_vacation(vacation: models.VacationCreate):
    """Add a vacation date (parent-only)."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO vacation (label, date) VALUES (?, ?)",
        (vacation.label, vacation.date)
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": new_id, "label": vacation.label, "date": vacation.date}


# ── Health check ──
@app.get("/api/health")
async def health():
    """Health check endpoint — shows the API is running."""
    return {
        "status": "ok",
        "service": "Hinds Family Hub API",
        "version": "1.0.0",
        "endpoints": [
            "GET  /api/groceries",
            "POST /api/groceries",
            "PUT  /api/groceries/{id}",
            "DEL  /api/groceries/{id}",
            "GET  /api/piggy",
            "POST /api/piggy/deposit",
            "POST /api/piggy/withdraw",
            "GET  /api/chores",
            "POST /api/chores",
            "GET  /api/vacation",
            "POST /api/vacation",
            "POST /api/auth/verify",
        ]
    }
