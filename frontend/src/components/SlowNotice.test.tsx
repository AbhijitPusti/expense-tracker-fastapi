import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "../App";
import { AuthProvider } from "../auth/AuthContext";
import { saveToken } from "../auth/token";
import { ExpenseForm } from "./ExpenseForm";

const NOTICE = /server may be waking up/;

let reply: (response: Response) => void;

beforeEach(() => {
  vi.useFakeTimers();
  // A server that says nothing until the test calls reply().
  vi.stubGlobal("fetch", () => new Promise<Response>((resolve) => (reply = resolve)));
});
afterEach(() => vi.useRealTimers());

const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

function openApp(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}

test("a slow login is explained after 5 seconds, until the reply comes", async () => {
  openApp("/login");
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "a@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "wrong one" } });
  fireEvent.click(screen.getByRole("button", { name: "Log in" }));

  await wait(4999);
  expect(screen.queryByText(NOTICE)).toBeNull();
  await wait(1);
  expect(screen.getByText(NOTICE)).toBeTruthy();

  reply(Response.json({ detail: "Incorrect email or password" }, { status: 401 }));
  await wait(0);
  expect(screen.queryByText(NOTICE)).toBeNull();
  expect(screen.getByRole("alert").textContent).toBe("Incorrect email or password");
});

test("a slow expense list is explained", async () => {
  saveToken("some-token");
  openApp("/expenses");

  await wait(5000);
  expect(screen.getByText(NOTICE)).toBeTruthy();
});

test("a slow save is explained", async () => {
  render(<ExpenseForm onSave={() => new Promise(() => {})} />);
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Tea" } });
  fireEvent.change(screen.getByLabelText("Amount (₹)"), { target: { value: "20" } });
  fireEvent.click(screen.getByRole("button", { name: "Add expense" }));

  await wait(5000);
  expect(screen.getByText(NOTICE)).toBeTruthy();
});
