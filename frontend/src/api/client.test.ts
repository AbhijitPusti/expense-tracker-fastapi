import { beforeEach, expect, test, vi } from "vitest";

import { getToken, saveToken } from "../auth/token";
import { api, setSessionEndedHandler } from "./client";

const fetchMock = vi.fn<typeof fetch>();
const sessionEnded = vi.fn();

beforeEach(() => {
  fetchMock.mockReset();
  sessionEnded.mockReset();
  vi.stubGlobal("fetch", fetchMock);
  setSessionEndedHandler(sessionEnded);
});

test("sends the token and the JSON body", async () => {
  saveToken("abc");
  fetchMock.mockResolvedValue(Response.json({ id: 1 }));

  const reply = await api("/things", { method: "POST", body: { name: "x" } });

  expect(reply).toEqual({ id: 1 });
  expect(fetchMock).toHaveBeenCalledWith("/api/things", {
    method: "POST",
    headers: { Authorization: "Bearer abc", "Content-Type": "application/json" },
    body: '{"name":"x"}',
  });
});

test("sends no Authorization header when logged out", async () => {
  fetchMock.mockResolvedValue(Response.json({}));

  await api("/things");

  expect(fetchMock.mock.calls[0][1]?.headers).toEqual({});
});

test("accepts an empty 204 reply", async () => {
  fetchMock.mockResolvedValue(new Response(null, { status: 204 }));

  expect(await api("/things/1", { method: "DELETE" })).toBeUndefined();
});

test("a 401 with a token clears it and ends the session", async () => {
  saveToken("expired");
  fetchMock.mockResolvedValue(
    Response.json({ detail: "Not authenticated" }, { status: 401 }),
  );

  await expect(api("/auth/me")).rejects.toMatchObject({ status: 401 });

  expect(getToken()).toBeNull();
  expect(sessionEnded).toHaveBeenCalledOnce();
});

test("a 401 for an old token does not clear a newer one", async () => {
  saveToken("old");
  fetchMock.mockImplementation(async () => {
    saveToken("new");
    return Response.json({ detail: "Not authenticated" }, { status: 401 });
  });

  await expect(api("/auth/me")).rejects.toMatchObject({ status: 401 });

  expect(getToken()).toBe("new");
  expect(sessionEnded).not.toHaveBeenCalled();
});

test.each([
  [409, { detail: "Email is already registered" }, "Email is already registered"],
  [
    422,
    { detail: [{ loc: ["body", "title"], msg: "Value error, must not be blank" }] },
    "title: must not be blank",
  ],
  [500, null, "The server has a problem. Please try again."],
  [404, "not the usual shape", "Something went wrong. Please try again."],
])("explains a %i error", async (status, body, message) => {
  fetchMock.mockResolvedValue(Response.json(body, { status }));

  await expect(api("/things")).rejects.toMatchObject({ status, message });
});

test("explains when the server can't be reached", async () => {
  fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));

  await expect(api("/things")).rejects.toMatchObject({
    status: 0,
    message: "Can't reach the server. Check your connection.",
  });
});
