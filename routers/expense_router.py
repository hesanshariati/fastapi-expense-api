from enum import Enum
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from i18n import get_t
from models import Category, Expense, User

router = APIRouter(prefix="/expenses", tags=["expenses"])


class CategoryName(str, Enum):
    food = "food"
    transport = "transport"
    entertainment = "entertainment"
    health = "health"
    other = "other"


class ExpenseIn(BaseModel):
    description: str = Field(min_length=3, max_length=200)
    amount: float = Field(gt=0)
    category: CategoryName = CategoryName.other

    @field_validator("description")
    @classmethod
    def no_digits_only(cls, v: str) -> str:
        if v.strip().isdigit():
            raise ValueError("description cannot be only digits")
        return v.strip()


class ExpenseOut(BaseModel):
    id: int
    description: str
    amount: float
    category: str

    model_config = {"from_attributes": True}


def _get_or_create_category(db: Session, name: str) -> Category:
    cat = db.query(Category).filter(Category.name == name).first()
    if not cat:
        cat = Category(name=name)
        db.add(cat)
        db.flush()
    return cat


@router.post("", response_model=ExpenseOut, status_code=201)
def create_expense(
    body: ExpenseIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    t: Callable = Depends(get_t),
):
    cat = _get_or_create_category(db, body.category.value)
    expense = Expense(
        description=body.description,
        amount=body.amount,
        category_id=cat.id,
        user_id=current_user.id,
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return _to_out(expense)


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expenses = db.query(Expense).filter(Expense.user_id == current_user.id).all()
    return [_to_out(e) for e in expenses]


@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    t: Callable = Depends(get_t),
):
    expense = _get_owned(expense_id, current_user.id, db, t)
    return _to_out(expense)


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    body: ExpenseIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    t: Callable = Depends(get_t),
):
    expense = _get_owned(expense_id, current_user.id, db, t)
    cat = _get_or_create_category(db, body.category.value)
    expense.description = body.description
    expense.amount = body.amount
    expense.category_id = cat.id
    db.commit()
    db.refresh(expense)
    return _to_out(expense)


@router.delete("/{expense_id}", status_code=204)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    t: Callable = Depends(get_t),
):
    expense = _get_owned(expense_id, current_user.id, db, t)
    db.delete(expense)
    db.commit()


def _get_owned(expense_id: int, user_id: int, db: Session, t: Callable) -> Expense:
    expense = db.query(Expense).filter(
        Expense.id == expense_id, Expense.user_id == user_id
    ).first()
    if not expense:
        raise HTTPException(status_code=404, detail=t("expense_not_found"))
    return expense


def _to_out(expense: Expense) -> ExpenseOut:
    return ExpenseOut(
        id=expense.id,
        description=expense.description,
        amount=expense.amount,
        category=expense.category.name if expense.category else "other",
    )
