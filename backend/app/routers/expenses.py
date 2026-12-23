from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Expense
from app.schemas import (
    ExpenseCreate,
    ExpenseListResponse,
    ExpenseResponse,
    ExpenseUpdate,
)
from app.security import CurrentUser

router = APIRouter(prefix="/expenses", tags=["expenses"])

DbSession = Annotated[Session, Depends(get_db)]


def get_own_expense(
    # The upper limit is the largest id the column can hold.
    expense_id: Annotated[int, Path(ge=1, le=2**31 - 1)],
    user: CurrentUser,
    db: DbSession,
) -> Expense:
    """Find an expense only if it belongs to the current user.

    Someone else's expense gives the same 404 as one that does not exist, so
    the reply never reveals which ids are in use.
    """
    expense = db.scalar(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id)
    )
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Expense not found")
    return expense


OwnExpense = Annotated[Expense, Depends(get_own_expense)]


@router.get("", response_model=ExpenseListResponse)
def list_expenses(user: CurrentUser, db: DbSession):
    expenses = db.scalars(
        select(Expense)
        .where(Expense.user_id == user.id)
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
    )
    return {"items": expenses.all()}


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ExpenseResponse)
def create_expense(data: ExpenseCreate, user: CurrentUser, db: DbSession) -> Expense:
    # The owner always comes from the token, never from the request body.
    expense = Expense(**data.model_dump(), user_id=user.id)
    db.add(expense)
    db.commit()
    return expense


@router.get("/{expense_id}", response_model=ExpenseResponse)
def read_expense(expense: OwnExpense) -> Expense:
    return expense


@router.patch("/{expense_id}", response_model=ExpenseResponse)
def update_expense(data: ExpenseUpdate, expense: OwnExpense, db: DbSession) -> Expense:
    # exclude_unset keeps only the fields that the request really contained.
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(expense, field, value)
    db.commit()
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense: OwnExpense, db: DbSession) -> None:
    db.delete(expense)
    db.commit()
