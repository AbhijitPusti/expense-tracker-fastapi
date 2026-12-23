from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dates import Period, rolling_range, today_in_india
from app.models import Expense
from app.schemas import (
    ExpenseCreate,
    ExpenseFilters,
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


def filter_conditions(filters: ExpenseFilters, user_id: int) -> list[ColumnElement]:
    """Turn the filters into conditions that must all be true."""
    conditions = [Expense.user_id == user_id]

    if filters.period is not None:
        if filters.period == Period.CUSTOM:
            start, end = filters.start_date, filters.end_date
        else:
            start, end = rolling_range(filters.period, today_in_india())
        # BETWEEN includes both ends.
        conditions.append(Expense.expense_date.between(start, end))

    if filters.category is not None:
        conditions.append(Expense.category == filters.category)

    return conditions


@router.get("")
def list_expenses(
    filters: Annotated[ExpenseFilters, Query()], user: CurrentUser, db: DbSession
) -> ExpenseListResponse:
    conditions = filter_conditions(filters, user.id)

    # The database counts and adds up every match, not just this page.
    # SUM of no rows is NULL, so coalesce turns it into 0.
    total, total_amount = db.execute(
        select(
            func.count(), func.coalesce(func.sum(Expense.amount_paise), 0)
        ).where(*conditions)
    ).one()

    page = db.scalars(
        select(Expense)
        .where(*conditions)
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
        .limit(filters.limit)
        .offset(filters.offset)
    )
    return ExpenseListResponse(
        items=[ExpenseResponse.model_validate(expense) for expense in page],
        total=total,
        total_amount_paise=int(total_amount),  # Postgres returns a Decimal
    )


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
