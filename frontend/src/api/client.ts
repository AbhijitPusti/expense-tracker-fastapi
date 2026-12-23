import { clearToken, getToken } from "../auth/token";

export class ApiError extends Error {
  // 0 means that no reply arrived at all.
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

let onSessionEnded = () => {};

/** Choose what happens when the backend stops accepting our token. */
export function setSessionEndedHandler(handler: () => void) {
  onSessionEnded = handler;
}

type Problem = { loc: (string | number)[]; msg: string };

/** Turn an error reply into one sentence that we can show to the user. */
async function readErrorMessage(response: Response): Promise<string> {
  if (response.status >= 500) {
    return "The server has a problem. Please try again.";
  }
  const body = await response.json().catch(() => null);
  if (typeof body?.detail === "string") {
    return body.detail;
  }
  if (Array.isArray(body?.detail)) {
    return (body.detail as Problem[])
      .map(({ loc, msg }) => `${loc.at(-1)}: ${msg.replace("Value error, ", "")}`)
      .join(". ");
  }
  return "Something went wrong. Please try again.";
}

/** Call the backend. Every request in the app goes through here. */
export async function api<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection.");
  }

  if (!response.ok) {
    // A 401 without a token is only a failed login. With a token, it means the
    // token no longer works, unless a newer one has replaced it meanwhile.
    if (response.status === 401 && token && token === getToken()) {
      clearToken();
      onSessionEnded();
    }
    throw new ApiError(response.status, await readErrorMessage(response));
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
