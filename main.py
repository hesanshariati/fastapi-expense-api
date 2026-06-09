from fastapi import FastAPI

from routers.auth_router import router as auth_router
from routers.expense_router import router as expense_router

app = FastAPI(title="Expense Manager")

app.include_router(auth_router)
app.include_router(expense_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
