import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, test, vi } from "vitest";

import { App } from "./App";
import { AuthProvider } from "./auth/AuthContext";
import { getToken, saveToken } from "./auth/token";

type Reply = { status?: number; body: unknown };

const ME = { body: { id: 1, email: "asha@example.com" } };
const EMPTY_LIST = { body: { items: [], total: 0, total_amount_paise: 0 } };
const TOKEN = { body: { access_token: "new-token", token_type: "bearer" } };

/** Replace the backend with fixed replies, and return the calls it received. */
function fakeBackend(replies: Record<string, Reply>) {
  const allReplies: Record<string, Reply> = { "/api/expenses": EMPTY_LIST, ...replies };
  const calls: string[] = [];
  vi.stubGlobal("fetch", async (url: string) => {
    const path = url.split("?")[0];
    calls.push(path);
    const reply = allReplies[path];
    if (!reply) throw new Error(`Unexpected request: ${path}`);
    return Response.json(reply.body, { status: reply.status ?? 200 });
  });
  return calls;
}

function openPage(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}

function submitForm(button: string) {
  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: "asha@example.com" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "correct horse" },
  });
  fireEvent.click(screen.getByRole("button", { name: button }));
}

test.each(["/expenses", "/", "/unknown"])(
  "a logged-out visitor to %s is sent to login",
  (path) => {
    fakeBackend({});
    openPage(path);

    expect(screen.getByRole("heading", { name: "Log in" })).toBeTruthy();
  },
);

test("login saves the token and opens the expenses page", async () => {
  fakeBackend({ "/api/auth/login": TOKEN, "/api/auth/me": ME });
  openPage("/login");
  submitForm("Log in");

  expect(await screen.findByText("asha@example.com")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Your expenses" })).toBeTruthy();
  expect(getToken()).toBe("new-token");
});

test("a failed login shows why and stays on the page", async () => {
  fakeBackend({
    "/api/auth/login": {
      status: 401,
      body: { detail: "Incorrect email or password" },
    },
  });
  openPage("/login");
  submitForm("Log in");

  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("Incorrect email or password");
  expect(getToken()).toBeNull();
  const button = screen.getByRole<HTMLButtonElement>("button", { name: "Log in" });
  expect(button.disabled).toBe(false); // ready for another try
});

test("signup creates the account and then logs in", async () => {
  const calls = fakeBackend({
    "/api/auth/signup": { status: 201, body: ME.body },
    "/api/auth/login": TOKEN,
    "/api/auth/me": ME,
  });
  openPage("/signup");
  submitForm("Sign up");

  expect(await screen.findByText("asha@example.com")).toBeTruthy();
  expect(calls.slice(0, 2)).toEqual(["/api/auth/signup", "/api/auth/login"]);
});

test("signup with a taken email shows the reason", async () => {
  fakeBackend({
    "/api/auth/signup": {
      status: 409,
      body: { detail: "Email is already registered" },
    },
  });
  openPage("/signup");
  submitForm("Sign up");

  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("Email is already registered");
});

test("the button is disabled while the request is running", () => {
  vi.stubGlobal("fetch", () => new Promise(() => {})); // never replies
  openPage("/login");
  submitForm("Log in");

  const button = screen.getByRole<HTMLButtonElement>("button");
  expect(button.disabled).toBe(true);
});

test("an expired token is cleared and leads back to login", async () => {
  saveToken("expired");
  fakeBackend({
    "/api/auth/me": { status: 401, body: { detail: "Not authenticated" } },
  });
  openPage("/expenses");

  expect(await screen.findByRole("heading", { name: "Log in" })).toBeTruthy();
  expect(getToken()).toBeNull();
});

test("a logged-in user who opens login goes to expenses", async () => {
  saveToken("valid");
  fakeBackend({ "/api/auth/me": ME });
  openPage("/login");

  expect(await screen.findByText("asha@example.com")).toBeTruthy();
});

test("logout clears the token and shows login", async () => {
  saveToken("valid");
  fakeBackend({ "/api/auth/me": ME });
  openPage("/expenses");
  await screen.findByText("asha@example.com");
  fireEvent.click(screen.getByRole("button", { name: "Log out" }));

  expect(screen.getByRole("heading", { name: "Log in" })).toBeTruthy();
  expect(getToken()).toBeNull();
});

/** Do what the browser does when another tab changes localStorage. */
function changeTokenInAnotherTab(change: () => void) {
  act(() => {
    change();
    window.dispatchEvent(new StorageEvent("storage"));
  });
}

test("logging out in another tab shows login here too", async () => {
  saveToken("valid");
  fakeBackend({ "/api/auth/me": ME });
  openPage("/expenses");
  await screen.findByText("asha@example.com");

  changeTokenInAnotherTab(() => localStorage.clear());

  expect(screen.getByRole("heading", { name: "Log in" })).toBeTruthy();
  expect(screen.queryByText("asha@example.com")).toBeNull();
});

test("switching account in another tab replaces the data here", async () => {
  saveToken("asha-token");
  fakeBackend({ "/api/auth/me": ME });
  openPage("/expenses");
  await screen.findByText("asha@example.com");

  fakeBackend({ "/api/auth/me": { body: { id: 2, email: "ravi@example.com" } } });
  changeTokenInAnotherTab(() => saveToken("ravi-token"));

  expect(screen.queryByText("asha@example.com")).toBeNull(); // gone at once
  expect(await screen.findByText("ravi@example.com")).toBeTruthy();
});
