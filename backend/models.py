from pydantic import BaseModel, Field
from typing import Optional


# ── Grocery ──
class GroceryItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    checked: bool = False


class GroceryUpdate(BaseModel):
    checked: bool


# ── Piggy Bank ──
class PiggyDeposit(BaseModel):
    name: str = Field(..., pattern="^(caylee|sarah)$")
    amount: float = Field(..., gt=0, le=10000)


class PiggyWithdraw(BaseModel):
    name: str = Field(..., pattern="^(caylee|sarah)$")
    amount: float = Field(..., gt=0)


# ── Chore ──
class ChoreCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    assigned_to: Optional[str] = None
    week: Optional[int] = None


class ChoreToggle(BaseModel):
    completed: bool


# ── PIN ──
class PinVerify(BaseModel):
    pin: str = Field(..., pattern="^\\d{4}$", description="4-digit PIN")


class PinSet(BaseModel):
    pin: str = Field(..., pattern="^\\d{4}$")


# ── Vacation ──
class VacationCreate(BaseModel):
    label: str = Field(..., min_length=1, max_length=100)
    date: str = Field(..., pattern="^\\d{4}-\\d{2}-\\d{2}$", description="YYYY-MM-DD format")
