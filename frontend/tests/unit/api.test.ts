import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiClientError, api } from "@/lib/api";

describe("api client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("parses a successful JSON response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ version: "v1", resource_groups: ["scan"] }),
      }),
    );
    const meta = await api.meta();
    expect(meta.version).toBe("v1");
    expect(meta.resource_groups).toContain("scan");
  });

  it("throws ApiClientError on an error envelope", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        statusText: "Not Found",
        json: async () => ({ error: { code: "not_found", message: "nope", details: {} } }),
      }),
    );
    await expect(api.version()).rejects.toBeInstanceOf(ApiClientError);
    await expect(api.version()).rejects.toMatchObject({ status: 404, code: "not_found" });
  });
});
