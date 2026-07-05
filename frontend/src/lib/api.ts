/**
 * Minimal typed API client for the SwingScan backend.
 *
 * Phase 0 covers the system + v1 meta endpoints. As the OpenAPI schema grows,
 * `src/types/api.ts` will be generated from it and these hand-written types
 * replaced by generated ones (see scripts/generate-types.ts).
 */

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

export interface VersionInfo {
  name: string;
  version: string;
  environment: string;
  git_sha: string;
}

export interface ApiMeta {
  version: string;
  resource_groups: string[];
}

export interface ApiError {
  code: string;
  message: string;
  details: Record<string, unknown>;
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;

  constructor(status: number, error: ApiError) {
    super(error.message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = error.code;
    this.details = error.details;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { Accept: "application/json", ...init?.headers },
  });

  if (!res.ok) {
    let body: { error?: ApiError } = {};
    try {
      body = (await res.json()) as { error?: ApiError };
    } catch {
      // non-JSON error body — fall through to a generic error
    }
    throw new ApiClientError(
      res.status,
      body.error ?? { code: "unknown", message: res.statusText, details: {} },
    );
  }

  return (await res.json()) as T;
}

export const api = {
  version: () => request<VersionInfo>("/version"),
  meta: () => request<ApiMeta>("/api/v1/meta"),
  healthz: () => request<{ status: string }>("/healthz"),
};
