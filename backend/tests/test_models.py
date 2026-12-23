import datetime as dt

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.models import Category, Expense, User


@pytest.fixture
def user(db):
    user = User(email="asha@example.com", password_hash="not-a-real-hash")
    db.add(user)
    db.commit()
    return user


def make_expense(user_id: int, **changes) -> Expense:
    values = {
        "user_id": user_id,
        "title": "Vegetables",
        "amount_paise": 12550,
        "category": Category.GROCERIES,
        "expense_date": dt.date(2026, 12, 23),
    }
    return Expense(**(values | changes))


def test_expense_is_saved_and_read_back(db, user):
    db.add(make_expense(user.id))
    db.commit()
    db.expire_all()  # forget cached values, so they are read from the database

    [expense] = user.expenses
    assert expense.amount_paise == 12550
    assert expense.category is Category.GROCERIES
    assert expense.expense_date == dt.date(2026, 12, 23)
    assert expense.note is None
    assert expense.created_at is not None
    assert expense.updated_at is not None


def test_email_is_stored_lowercase(db):
    user = User(email="  Ravi@Example.COM ", password_hash="x")
    db.add(user)
    db.commit()

    assert db.scalar(text("SELECT email FROM users")) == "ravi@example.com"


def test_same_email_in_different_case_is_rejected(db, user):
    db.add(User(email="ASHA@example.com", password_hash="x"))

    with pytest.raises(IntegrityError, match="(?i)unique"):
        db.commit()


@pytest.mark.parametrize("amount", [0, -1])
def test_amount_must_be_positive(db, user, amount):
    db.add(make_expense(user.id, amount_paise=amount))

    with pytest.raises(IntegrityError, match="amount_positive"):
        db.commit()


def test_smallest_and_very_large_amounts_are_accepted(db, user):
    db.add_all([make_expense(user.id, amount_paise=n) for n in (1, 10**12)])
    db.commit()

    assert sorted(e.amount_paise for e in user.expenses) == [1, 10**12]


def test_expense_needs_an_existing_user(db):
    db.add(make_expense(user_id=999))

    with pytest.raises(IntegrityError, match="(?i)foreign key"):
        db.commit()


def test_database_rejects_unknown_category(db, user):
    db.add(make_expense(user.id))
    db.commit()

    # Plain SQL skips the Python enum, so this tests the database's own check.
    with pytest.raises(IntegrityError, match="ck_expenses_category"):
        db.execute(text("UPDATE expenses SET category = 'Travel'"))


def test_database_errors_do_not_show_saved_values(db, user):
    db.add(User(email=user.email, password_hash="private-hash"))

    with pytest.raises(IntegrityError) as error:
        db.commit()

    assert "private-hash" not in str(error.value)
