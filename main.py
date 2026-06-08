from enum import Enum

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

app = FastAPI(title="Expense Manager")

# In-memory store: { id -> expense dict }
expenses: dict[int, dict] = {}
_next_id = 1


class Category(str, Enum):
    food = "food"
    transport = "transport"
    entertainment = "entertainment"
    health = "health"
    other = "other"


class ExpenseIn(BaseModel):
    description: str = Field(min_length=3, max_length=200)
    amount: float = Field(gt=0, description="Must be a positive number")
    category: Category = Category.other

    @field_validator("description")
    @classmethod
    def no_digits_only(cls, v: str) -> str:
        if v.strip().isdigit():
            raise ValueError("description cannot be only digits")
        return v.strip()


class Expense(BaseModel):
    id: int
    description: str
    amount: float
    category: Category


def _next() -> int:
    global _next_id
    id_ = _next_id
    _next_id += 1
    return id_


@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(body: ExpenseIn):
    id_ = _next()
    expenses[id_] = {"id": id_, "description": body.description, "amount": body.amount, "category": body.category}
    return expenses[id_]


@app.get("/expenses", response_model=list[Expense])
def list_expenses():
    return list(expenses.values())


@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(expense_id: int):
    if expense_id not in expenses:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expenses[expense_id]


@app.put("/expenses/{expense_id}", response_model=Expense)
def update_expense(expense_id: int, body: ExpenseIn):
    if expense_id not in expenses:
        raise HTTPException(status_code=404, detail="Expense not found")
    expenses[expense_id].update({"description": body.description, "amount": body.amount, "category": body.category})
    return expenses[expense_id]


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int):
    if expense_id not in expenses:
        raise HTTPException(status_code=404, detail="Expense not found")
    del expenses[expense_id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
