import { afterEach, describe, expect, it, vi } from "vitest";
import { api, query, setToken } from "./api";

afterEach(() => { vi.unstubAllGlobals(); setToken(""); });

describe("api client", () => {
  it("drops empty query values", () => {
    expect(query({ q: "a b", level: "", grouped: false, page: 2 })).toBe("?q=a+b&page=2");
  });
  it("sends the bearer token and surfaces server errors", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "bad input" }), { status: 422 }));
    vi.stubGlobal("fetch", fetchMock);
    setToken("abc");
    await expect(api.get("/x")).rejects.toThrow("bad input");
    expect(fetchMock.mock.calls[0][1].headers.get("Authorization")).toBe("Bearer abc");
  });
});
