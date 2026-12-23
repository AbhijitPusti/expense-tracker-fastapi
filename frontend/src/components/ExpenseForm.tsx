import { useState } from "react";
import type { FormEvent } from "react";

import { CATEGORIES } from "../api/expenses";
import type { Category, Expense, ExpenseInput } from "../api/expenses";
import { todayInIndia } from "../dates";
import { parseRupees, toRupeesInput } from "../money";
import { SlowNotice } from "./SlowNotice";

type Props = {
  expense?: Expense; // given when editing, left out when adding
  onSave: (input: ExpenseInput) => Promise<void>;
  onCancel?: () => void;
};

export function ExpenseForm({ expense, onSave, onCancel }: Props) {
  const isEditing = expense !== undefined;
  const [title, setTitle] = useState(expense?.title ?? "");
  const [amount, setAmount] = useState(expense ? toRupeesInput(expense.amount_paise) : "");
  const [category, setCategory] = useState<Category>(expense?.category ?? "Groceries");
  const [date, setDate] = useState(expense?.expense_date ?? todayInIndia());
  const [note, setNote] = useState(expense?.note ?? "");
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();

    const amountPaise = parseRupees(amount);
    if (!title.trim()) return setError("Enter a title.");
    if (amountPaise === null) {
      return setError("Enter an amount above 0 with at most 2 decimals, such as 125.50.");
    }

    setError("");
    setIsSaving(true);
    try {
      await onSave({
        title: title.trim(),
        amount_paise: amountPaise,
        category,
        expense_date: date,
        note: note.trim() || null,
      });
      if (!isEditing) {
        // Keep the category and date, which are often the same for the next one.
        setTitle("");
        setAmount("");
        setNote("");
      }
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong.");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <form className="panel expense-form" onSubmit={handleSubmit}>
      <h2>{isEditing ? "Edit expense" : "Add an expense"}</h2>
      <label className="wide">
        Title
        <input
          required
          maxLength={200}
          autoFocus={isEditing}
          value={title}
          onChange={(event) => setTitle(event.target.value)}
        />
      </label>
      <label>
        Amount (₹)
        <input
          required
          inputMode="decimal"
          autoComplete="off"
          placeholder="125.50"
          value={amount}
          onChange={(event) => setAmount(event.target.value)}
        />
      </label>
      <label>
        Date
        <input
          type="date"
          required
          max="9999-12-31"
          value={date}
          onChange={(event) => setDate(event.target.value)}
        />
      </label>
      <label className="wide">
        Category
        <select
          value={category}
          onChange={(event) => setCategory(event.target.value as Category)}
        >
          {CATEGORIES.map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
      </label>
      <label className="wide">
        Note (optional)
        <input
          maxLength={1000}
          value={note}
          onChange={(event) => setNote(event.target.value)}
        />
      </label>
      {error && (
        <p role="alert" className="error wide">
          {error}
        </p>
      )}
      <div className="actions wide">
        <button type="submit" disabled={isSaving}>
          {isSaving ? "Saving…" : isEditing ? "Save changes" : "Add expense"}
        </button>
        {onCancel && (
          <button type="button" className="secondary" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
      {isSaving && <SlowNotice />}
    </form>
  );
}
