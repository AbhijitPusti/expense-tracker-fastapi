import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, test, vi } from "vitest";

import type { Expense } from "../api/expenses";
import { AuthProvider } from "../auth/AuthContext";
import { Expenses } from "./Expenses";

type Call = { method: string; url: URL; body: unknown };

let saved: Expense[];
let calls: Call[];
let failNextSave: { status: number; detail: string } | null;
let listIsBroken: boolean;

const TEA: Expense = {
  id: 1,
  title: "Tea",
  amount_paise: 2000,
  category: "Groceries",
  expense_date: "2026-12-23",
  note: "With Ravi",
};

const manyExpenses = (count: number) =>
  Array.from({ length: count }, (_, i) => ({ ...TEA, id: i + 1, title: `Item ${i + 1}` }));

/** A small stand-in for the backend that remembers expenses. */
async function fakeFetch(path: string, init: RequestInit): Promise<Response> {
  const url = new URL(path, "http://test");
  const method = init.method ?? "GET";
  const body = init.body ? JSON.parse(String(init.body)) : undefined;
  calls.push({ method, url, body });

  if (url.pathname === "/api/auth/me") {
    return Response.json({ id: 1, email: "asha@example.com" });
  }
  if (method === "GET") {
    if (listIsBroken) return new Response(null, { status: 500 });
    const offset = Number(url.searchParams.get("offset"));
    return Response.json({
      items: saved.slice(offset, offset + 20),
      total: saved.length,
      total_amount_paise: saved.reduce((sum, e) => sum + e.amount_paise, 0),
    });
  }
  if (failNextSave) {
    const { status, detail } = failNextSave;
    failNextSave = null;
    return Response.json({ detail }, { status });
  }
  const id = Number(url.pathname.split("/").at(-1));
  if (method === "POST") {
    saved = [{ ...body, id: saved.length + 1 }, ...saved];
    return Response.json(saved[0], { status: 201 });
  }
  if (method === "PATCH") {
    saved = saved.map((e) => (e.id === id ? { ...e, ...body } : e));
    return Response.json(saved.find((e) => e.id === id));
  }
  saved = saved.filter((e) => e.id !== id);
  return new Response(null, { status: 204 });
}

beforeEach(() => {
  saved = [TEA];
  calls = [];
  failNextSave = null;
  listIsBroken = false;
  vi.stubGlobal("fetch", fakeFetch);
});

function openPage() {
  render(
    <MemoryRouter>
      <AuthProvider>
        <Expenses />
      </AuthProvider>
    </MemoryRouter>,
  );
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
const click = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const lists = () =>
  calls.filter((c) => c.method === "GET" && c.url.pathname === "/api/expenses");
const lastQuery = () => Object.fromEntries(lists().at(-1)!.url.searchParams);
const changes = () => calls.filter((c) => c.method !== "GET");

test("shows expenses with the total in rupees", async () => {
  saved = [TEA, { ...TEA, id: 2, title: "Fridge", amount_paise: 12500050 }];
  openPage();

  expect(await screen.findByText("Fridge")).toBeTruthy();
  expect(screen.getByText("₹1,25,000.50")).toBeTruthy();
  expect(screen.getByText("₹1,25,020.50")).toBeTruthy(); // the total
  expect(screen.getByText("2 expenses")).toBeTruthy();
});

test("adding sends paise, updates the list and clears the form", async () => {
  openPage();
  await screen.findByText("Tea");
  type("Title", " Medicine ");
  type("Amount (₹)", "1.15");
  type("Category", "Health");
  type("Date", "2026-12-20");
  click("Add expense");

  expect(await screen.findByText("Medicine")).toBeTruthy();
  expect(changes()[0].body).toEqual({
    title: "Medicine",
    amount_paise: 115,
    category: "Health",
    expense_date: "2026-12-20",
    note: null,
  });
  expect(screen.getByText("₹21.15")).toBeTruthy(); // the new total
  expect(screen.getByLabelText<HTMLInputElement>("Title").value).toBe("");
});

test("an invalid amount is explained and never sent", async () => {
  openPage();
  type("Title", "Medicine");
  type("Amount (₹)", "10.555");
  click("Add expense");

  expect((await screen.findByRole("alert")).textContent).toContain("at most 2 decimals");
  expect(changes()).toEqual([]);
});

test("a failed save keeps what was typed and shows the reason", async () => {
  failNextSave = { status: 422, detail: "Not allowed" };
  openPage();
  type("Title", "Medicine");
  type("Amount (₹)", "50");
  click("Add expense");

  expect((await screen.findByRole("alert")).textContent).toBe("Not allowed");
  expect(screen.getByLabelText<HTMLInputElement>("Title").value).toBe("Medicine");
});

test("editing starts with the current values and saves changes", async () => {
  openPage();
  await screen.findByText("Tea");
  click("Edit Tea");

  expect(screen.getByLabelText<HTMLInputElement>("Amount (₹)").value).toBe("20.00");
  expect(screen.getByLabelText<HTMLInputElement>("Note (optional)").value).toBe("With Ravi");
  type("Amount (₹)", "35");
  type("Note (optional)", "");
  click("Save changes");

  expect(await screen.findByText("1 expense")).toBeTruthy();
  await waitFor(() => expect(screen.getAllByText("₹35.00")).toHaveLength(2));
  expect(changes()[0]).toMatchObject({
    method: "PATCH",
    body: { amount_paise: 3500, note: null },
  });
  expect(screen.getByRole("heading", { name: "Add an expense" })).toBeTruthy();
});

test("cancelling an edit changes nothing", async () => {
  openPage();
  await screen.findByText("Tea");
  click("Edit Tea");
  type("Title", "Coffee");
  click("Cancel");

  expect(screen.getByLabelText<HTMLInputElement>("Title").value).toBe("");
  expect(changes()).toEqual([]);
});

test("deleting happens only after confirming", async () => {
  const confirm = vi.fn(() => false);
  vi.stubGlobal("confirm", confirm);
  openPage();
  await screen.findByText("Tea");

  click("Delete Tea");
  expect(changes()).toEqual([]);

  confirm.mockReturnValue(true);
  click("Delete Tea");
  expect(await screen.findByText("No expenses yet. Add your first one above.")).toBeTruthy();
});

test("filters are sent to the backend", async () => {
  openPage();
  await screen.findByText("Tea");
  type("Period", "week");
  type("Show category", "Health");

  await waitFor(() =>
    expect(lastQuery()).toEqual({
      limit: "20",
      offset: "0",
      period: "week",
      category: "Health",
    }),
  );
});

test("custom dates are sent only when both are filled in and in order", async () => {
  openPage();
  await screen.findByText("Tea");
  const before = lists().length;

  type("Period", "custom");
  type("From", "2026-12-20");
  expect(screen.getByText("Choose both dates.")).toBeTruthy();
  type("To", "2026-12-10");
  expect(screen.getByText("The first date must not be after the last.")).toBeTruthy();
  expect(lists()).toHaveLength(before);

  type("To", "2026-12-20");
  await waitFor(() => expect(lists()).toHaveLength(before + 1));
  expect(lastQuery()).toMatchObject({
    period: "custom",
    start_date: "2026-12-20",
    end_date: "2026-12-20",
  });
});

test("paging moves through the list, and a filter returns to page 1", async () => {
  saved = manyExpenses(21);
  openPage();
  expect(await screen.findByText("Page 1 of 2")).toBeTruthy();
  expect(screen.queryByText("Item 21")).toBeNull();

  click("Next");
  expect(await screen.findByText("Item 21")).toBeTruthy();
  expect(screen.getByRole<HTMLButtonElement>("button", { name: "Next" }).disabled).toBe(true);

  type("Period", "month");
  await waitFor(() => expect(lastQuery()).toMatchObject({ period: "month", offset: "0" }));
});

test("deleting the only expense on the last page goes back a page", async () => {
  vi.stubGlobal("confirm", () => true);
  saved = manyExpenses(21);
  openPage();
  await screen.findByText("Page 1 of 2");
  click("Next");
  await screen.findByText("Item 21");
  click("Delete Item 21");

  expect(await screen.findByText("Item 1")).toBeTruthy();
  expect(screen.getByText("20 expenses")).toBeTruthy();
});

test("a slow old reply does not replace a newer list", async () => {
  let sendSlowReply = () => {};
  const reply = (title: string) =>
    Response.json({ items: [{ ...TEA, title }], total: 1, total_amount_paise: 2000 });
  vi.stubGlobal("fetch", (path: string, init: RequestInit) => {
    if (path.includes("period=week")) {
      return new Promise((resolve) => {
        sendSlowReply = () => resolve(reply("Old"));
      });
    }
    if (path.includes("period=month")) return Promise.resolve(reply("New"));
    return fakeFetch(path, init);
  });
  openPage();
  await screen.findByText("Tea");
  type("Period", "week");
  type("Period", "month");
  await screen.findByText("New");
  sendSlowReply();
  await new Promise((resolve) => setTimeout(resolve, 20));

  expect(screen.getByText("New")).toBeTruthy();
  expect(screen.queryByText("Old")).toBeNull();
});

test("HTML in a title is shown as text", async () => {
  saved = [{ ...TEA, title: "<img src=x onerror=alert(1)>" }];
  openPage();

  expect(await screen.findByText("<img src=x onerror=alert(1)>")).toBeTruthy();
  expect(document.querySelector("img")).toBeNull();
});

test("shows a loading message until the list arrives", async () => {
  openPage();

  expect(screen.getByText("Loading your expenses…")).toBeTruthy();
  await screen.findByText("Tea");
  expect(screen.queryByText("Loading your expenses…")).toBeNull();
});

test("a failed load hides the old list, and Try again recovers", async () => {
  openPage();
  await screen.findByText("Tea");
  listIsBroken = true;
  type("Show category", "Health");

  expect((await screen.findByRole("alert")).textContent).toContain("The server has a problem");
  expect(screen.queryByText("Tea")).toBeNull();
  expect(screen.queryByText("1 expense")).toBeNull();

  listIsBroken = false;
  click("Try again");
  expect(await screen.findByText("Tea")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  expect(lastQuery()).toMatchObject({ category: "Health" });
});

test("an empty list says whether filters are the reason", async () => {
  saved = [];
  openPage();
  expect(await screen.findByText("No expenses yet. Add your first one above.")).toBeTruthy();

  type("Period", "week");
  expect(await screen.findByText("No expenses match these filters.")).toBeTruthy();
});

test("each change is confirmed with a message", async () => {
  vi.stubGlobal("confirm", () => true);
  openPage();
  await screen.findByText("Tea");
  const message = () => screen.getByRole("status").textContent;

  type("Title", "Medicine");
  type("Amount (₹)", "50");
  click("Add expense");
  await waitFor(() => expect(message()).toBe("Expense added."));

  await screen.findByText("Medicine");
  click("Edit Medicine");
  click("Save changes");
  await waitFor(() => expect(message()).toBe("Changes saved."));

  click("Delete Medicine");
  await waitFor(() => expect(message()).toBe("Expense deleted."));
});

test("adding with a filter on explains why it may not be visible", async () => {
  openPage();
  await screen.findByText("Tea");
  type("Period", "week");
  type("Title", "Medicine");
  type("Amount (₹)", "50");
  click("Add expense");

  await waitFor(() =>
    expect(screen.getByRole("status").textContent).toContain("check your filters"),
  );
});

test("deleting something already deleted explains it and refreshes the list", async () => {
  vi.stubGlobal("confirm", () => true);
  openPage();
  await screen.findByText("Tea");
  failNextSave = { status: 404, detail: "Expense not found" };
  saved = [];
  click("Delete Tea");

  expect((await screen.findByRole("alert")).textContent).toBe("Expense not found");
  await waitFor(() => expect(screen.queryByText("Tea")).toBeNull());
});
