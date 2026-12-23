import { api } from "./client";

export const CATEGORIES = [
  "Groceries",
  "Leisure",
  "Electronics",
  "Utilities",
  "Clothing",
  "Health",
  "Others",
] as const;
export type Category = (typeof CATEGORIES)[number];

/** What the form sends. */
export type ExpenseInput = {
  title: string;
  amount_paise: number;
  category: Category;
  expense_date: string;
  note: string | null;
};

export type Expense = ExpenseInput & { id: number };

export type ExpensePage = {
  items: Expense[];
  total: number;
  total_amount_paise: number;
};

/** An empty string means that the filter is not used. */
export type ExpenseFilters = {
  period: "" | "week" | "month" | "3months" | "custom";
  startDate: string;
  endDate: string;
  category: "" | Category;
};

export const NO_FILTERS: ExpenseFilters = {
  period: "",
  startDate: "",
  endDate: "",
  category: "",
};

export const PAGE_SIZE = 20;

/** Explain what is missing from the custom dates, or return "" if all is well. */
export function customDatesProblem(filters: ExpenseFilters): string {
  if (filters.period !== "custom") return "";
  if (!filters.startDate || !filters.endDate) return "Choose both dates.";
  // YYYY-MM-DD text sorts in date order.
  if (filters.startDate > filters.endDate) return "The first date must not be after the last.";
  return "";
}

export function listExpenses(filters: ExpenseFilters, offset: number) {
  const query = new URLSearchParams({
    limit: String(PAGE_SIZE),
    offset: String(offset),
  });
  if (filters.period) query.set("period", filters.period);
  if (filters.period === "custom") {
    query.set("start_date", filters.startDate);
    query.set("end_date", filters.endDate);
  }
  if (filters.category) query.set("category", filters.category);
  return api<ExpensePage>(`/expenses?${query}`);
}

export const createExpense = (body: ExpenseInput) =>
  api<Expense>("/expenses", { method: "POST", body });

export const updateExpense = (id: number, body: ExpenseInput) =>
  api<Expense>(`/expenses/${id}`, { method: "PATCH", body });

export const deleteExpense = (id: number) =>
  api<void>(`/expenses/${id}`, { method: "DELETE" });
