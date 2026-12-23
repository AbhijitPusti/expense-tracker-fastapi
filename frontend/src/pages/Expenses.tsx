import { useEffect, useState } from "react";

import { api } from "../api/client";
import {
  NO_FILTERS,
  PAGE_SIZE,
  createExpense,
  customDatesProblem,
  deleteExpense,
  listExpenses,
  updateExpense,
} from "../api/expenses";
import type { Expense, ExpenseFilters, ExpenseInput, ExpensePage } from "../api/expenses";
import { useAuth } from "../auth/AuthContext";
import { ExpenseForm } from "../components/ExpenseForm";
import { ExpenseList } from "../components/ExpenseList";
import { Filters } from "../components/Filters";
import { formatRupees } from "../money";

type User = { id: number; email: string };

export function Expenses() {
  const { logout } = useAuth();
  const [user, setUser] = useState<User | null>(null);
  const [filters, setFilters] = useState<ExpenseFilters>(NO_FILTERS);
  const [offset, setOffset] = useState(0);
  const [reloadCount, setReloadCount] = useState(0);
  const [page, setPage] = useState<ExpensePage | null>(null);
  const [editing, setEditing] = useState<Expense | null>(null);
  const [error, setError] = useState("");

  const datesProblem = customDatesProblem(filters);

  useEffect(() => {
    let isCurrent = true;
    api<User>("/auth/me")
      .then((me) => isCurrent && setUser(me))
      .catch((problem: Error) => isCurrent && setError(problem.message));
    return () => {
      isCurrent = false;
    };
  }, []);

  // Fetch the list again whenever the filters, page or data change.
  useEffect(() => {
    if (datesProblem) return;
    // Set to false when a newer request replaces this one, so that a slow old
    // reply can't overwrite a newer list.
    let isCurrent = true;
    listExpenses(filters, offset)
      .then((result) => {
        if (!isCurrent) return;
        if (result.items.length === 0 && offset > 0) {
          // The last expense on this page was deleted, so go back a page.
          setOffset(Math.max(0, offset - PAGE_SIZE));
          return;
        }
        setPage(result);
        setError("");
      })
      .catch((problem: Error) => isCurrent && setError(problem.message));
    return () => {
      isCurrent = false;
    };
  }, [filters, offset, reloadCount, datesProblem]);

  const reload = () => setReloadCount((count) => count + 1);

  function changeFilters(newFilters: ExpenseFilters) {
    setFilters(newFilters);
    setOffset(0);
  }

  async function handleAdd(input: ExpenseInput) {
    await createExpense(input);
    reload();
  }

  async function handleUpdate(input: ExpenseInput) {
    if (!editing) return;
    await updateExpense(editing.id, input);
    setEditing(null);
    reload();
  }

  async function handleDelete(expense: Expense) {
    if (!window.confirm(`Delete "${expense.title}"? This can't be undone.`)) return;
    try {
      await deleteExpense(expense.id);
      if (editing?.id === expense.id) setEditing(null);
      reload();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong.");
    }
  }

  return (
    <>
      <header className="topbar">
        <strong>Expense Tracker</strong>
        <span className="email">{user?.email}</span>
        <button type="button" className="secondary" onClick={logout}>
          Log out
        </button>
      </header>
      <main className="page">
        <h1>Your expenses</h1>

        {/* A new key makes React start a fresh form with the right values. */}
        {editing ? (
          <ExpenseForm
            key={editing.id}
            expense={editing}
            onSave={handleUpdate}
            onCancel={() => setEditing(null)}
          />
        ) : (
          <ExpenseForm key="new" onSave={handleAdd} />
        )}

        <Filters filters={filters} onChange={changeFilters} />

        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        {datesProblem && <p>{datesProblem}</p>}

        {!datesProblem && page && (
          <>
            <p className="total">
              <strong>{formatRupees(page.total_amount_paise)}</strong>{" "}
              <span className="muted">
                {page.total} {page.total === 1 ? "expense" : "expenses"}
              </span>
            </p>
            <ExpenseList
              expenses={page.items}
              onEdit={setEditing}
              onDelete={handleDelete}
            />
            {page.total > PAGE_SIZE && (
              <nav className="pager" aria-label="Pages">
                <button
                  type="button"
                  className="secondary"
                  disabled={offset === 0}
                  onClick={() => setOffset(offset - PAGE_SIZE)}
                >
                  Previous
                </button>
                <span>
                  Page {offset / PAGE_SIZE + 1} of {Math.ceil(page.total / PAGE_SIZE)}
                </span>
                <button
                  type="button"
                  className="secondary"
                  disabled={offset + PAGE_SIZE >= page.total}
                  onClick={() => setOffset(offset + PAGE_SIZE)}
                >
                  Next
                </button>
              </nav>
            )}
          </>
        )}
      </main>
    </>
  );
}
