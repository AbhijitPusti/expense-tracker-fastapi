import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// Start every test with an empty page, no saved token and the real fetch.
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});
