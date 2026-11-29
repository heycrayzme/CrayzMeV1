import { describe, expect, it, vi } from "vitest";

import { ApiClientError, fetchCategories, fetchExperiences } from "@/lib/api-client";

describe("Typed API Client", () => {
  it("parses backend JSON responses cleanly", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ items: [], total_items: 0 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const res = await fetchCategories();
    expect(res.total_items).toBe(0);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("throws ApiClientError on non-OK HTTP responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ error: { code: "validation_error", message: "Invalid page" } }),
          { status: 422, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    await expect(fetchExperiences({ page: 1 })).rejects.toBeInstanceOf(ApiClientError);
  });
});
