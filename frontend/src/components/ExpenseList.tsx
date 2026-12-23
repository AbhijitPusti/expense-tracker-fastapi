import type { Expense } from "../api/expenses";
import { formatDate } from "../dates";
import { formatRupees } from "../money";

type Props = {
  expenses: Expense[];
  hasFilters: boolean;
  onEdit: (expense: Expense) => void;
  onDelete: (expense: Expense) => void;
};

export function ExpenseList({ expenses, hasFilters, onEdit, onDelete }: Props) {
  if (expenses.length === 0) {
    return (
      <p>
        {hasFilters
          ? "No expenses match these filters."
          : "No expenses yet. Add your first one above."}
      </p>
    );
  }

  return (
    <ul className="expense-list">
      {expenses.map((expense) => (
        <li key={expense.id}>
          <div className="details">
            {/* React shows these as plain text, even if they contain HTML. */}
            <strong>{expense.title}</strong>
            <span className="muted">
              {expense.category} · {formatDate(expense.expense_date)}
            </span>
            {expense.note && <span className="muted">{expense.note}</span>}
          </div>
          <span className="amount">{formatRupees(expense.amount_paise)}</span>
          <div className="actions">
            <button
              type="button"
              className="secondary"
              aria-label={`Edit ${expense.title}`}
              onClick={() => onEdit(expense)}
            >
              Edit
            </button>
            <button
              type="button"
              className="secondary danger"
              aria-label={`Delete ${expense.title}`}
              onClick={() => onDelete(expense)}
            >
              Delete
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
