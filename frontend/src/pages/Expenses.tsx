import { useEffect, useState } from "react";

import { ApiError, api } from "../api/client";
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
import { SlowNotice } from "../components/SlowNotice";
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
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [deleteError, setDeleteError] = useState("");
  // An object, so that showing the same text twice restarts the timer.
  const [message, setMessage] = useState<{ text: string } | null>(null);

  const datesProblem = customDatesProblem(filters);
  const hasFilters = filters.period !== "" || filters.category !== "";

  useEffect(() => {
    if (user) return;
    let isCurrent = true;
    api<User>("/auth/me")
      .then((me) => isCurrent && setUser(me))
      // Only the email in the header is missing, so the page still works.
      // "Try again" below also asks for it again.
      .catch(() => {});
    return () => {
      isCurrent = false;
    };
  }, [user, reloadCount]);

  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(null), 5000);
    return () => clearTimeout(timer);
  }, [message]);

  // Fetch the list again whenever the filters, page or data change.
  useEffect(() => {
    if (datesProblem) return;
    // Set to false when a newer request replaces this one, so that a slow old
    // reply can't overwrite a newer list.
    let isCurrent = true;
    setIsLoading(true);
    setLoadError("");
    listExpenses(filters, offset)
      .then((result) => {
        if (!isCurrent) return;
        if (result.items.length === 0 && offset > 0) {
          // The last expense on this page was deleted, so go back a page.
          setOffset(Math.max(0, offset - PAGE_SIZE));
          return;
        }
        setPage(result);
        setIsLoading(false);
      })
      .catch((problem: Error) => {
        if (!isCurrent) return;
        setPage(null); // the old list doesn't belong to the new filters
        setLoadError(problem.message);
        setIsLoading(false);
      });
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
    setMessage({
      text: hasFilters
        ? "Expense added. If you can't see it, check your filters."
        : "Expense added.",
    });
    reload();
  }

  async function handleUpdate(input: ExpenseInput) {
    if (!editing) return;
    await updateExpense(editing.id, input);
    setEditing(null);
    setMessage({ text: "Changes saved." });
    reload();
  }

  async function handleDelete(expense: Expense) {
    if (!window.confirm(`Delete "${expense.title}"? This can't be undone.`)) return;
    setDeleteError("");
    try {
      await deleteExpense(expense.id);
      if (editing?.id === expense.id) setEditing(null);
      setMessage({ text: "Expense deleted." });
      reload();
    } catch (problem) {
      setDeleteError(problem instanceof Error ? problem.message : "Something went wrong.");
      // Already deleted, perhaps in another tab, so the list is out of date.
      if (problem instanceof ApiError && problem.status === 404) reload();
    }
  }

  // The last page fetched, unless the custom dates are still incomplete.
  const shownPage = datesProblem ? null : page;

  return (
    <>
      <header className="hero">
        <div className="topbar">
          <strong className="brand">
            <span className="brand-mark" aria-hidden="true">
              ₹
            </span>
            Expense Tracker
          </strong>
          <span className="email">{user?.email}</span>
          <button type="button" className="on-dark" onClick={logout}>
            Log out
          </button>
        </div>
        <div className="summary">
          <h1>Your expenses</h1>
          {shownPage && (
            <p className={isLoading ? "total updating" : "total"}>
              <strong>{formatRupees(shownPage.total_amount_paise)}</strong>{" "}
              <span>
                {shownPage.total} {shownPage.total === 1 ? "expense" : "expenses"}
              </span>
            </p>
          )}
        </div>
      </header>

      <main className="page">
        <div className="form-column">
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
        </div>

        <div className="list-column">
          <Filters filters={filters} onChange={changeFilters} />

          {deleteError && (
            <p role="alert" className="error panel">
              {deleteError}
            </p>
          )}
          {datesProblem && <p className="panel empty">{datesProblem}</p>}

          {!datesProblem && loadError && (
            <div role="alert" className="panel">
              <p className="error">{loadError}</p>
              <button type="button" className="secondary" onClick={reload}>
                Try again
              </button>
            </div>
          )}
          {!datesProblem && isLoading && !page && (
            <p className="panel empty">Loading your expenses…</p>
          )}
          {!datesProblem && isLoading && <SlowNotice />}

          {shownPage && (
            <div className={isLoading ? "updating" : undefined} aria-busy={isLoading}>
              <ExpenseList
                expenses={shownPage.items}
                hasFilters={hasFilters}
                onEdit={setEditing}
                onDelete={handleDelete}
              />
              {shownPage.total > PAGE_SIZE && (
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
                    Page {offset / PAGE_SIZE + 1} of{" "}
                    {Math.ceil(shownPage.total / PAGE_SIZE)}
                  </span>
                  <button
                    type="button"
                    className="secondary"
                    disabled={offset + PAGE_SIZE >= shownPage.total}
                    onClick={() => setOffset(offset + PAGE_SIZE)}
                  >
                    Next
                  </button>
                </nav>
              )}
            </div>
          )}
        </div>

        {/* Always present, so that screen readers notice when its text changes. */}
        <div role="status" className="message">
          {message?.text}
        </div>
      </main>
    </>
  );
}
