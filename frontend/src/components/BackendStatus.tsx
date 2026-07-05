"use client";

import { useEffect, useState } from "react";
import { api, type ApiMeta, type VersionInfo } from "@/lib/api";

type State =
  | { kind: "loading" }
  | { kind: "ok"; version: VersionInfo; meta: ApiMeta }
  | { kind: "error"; message: string };

export function BackendStatus() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.version(), api.meta()])
      .then(([version, meta]) => {
        if (!cancelled) setState({ kind: "ok", version, meta });
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setState({
            kind: "error",
            message: err instanceof Error ? err.message : "Unknown error",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (state.kind === "loading") {
    return <p className="text-sm text-muted">Connecting to API…</p>;
  }

  if (state.kind === "error") {
    return (
      <div className="rounded-card border border-bear/40 bg-bear/10 p-4">
        <p className="text-sm font-medium text-bear">API unreachable</p>
        <p className="mt-1 text-xs text-muted">{state.message}</p>
        <p className="mt-2 text-xs text-muted">
          Start the backend with <code className="font-mono">swingscan serve</code> and refresh.
        </p>
      </div>
    );
  }

  return (
    <div className="rounded-card border border-border bg-surface p-4">
      <div className="flex items-center gap-2">
        <span className="inline-block h-2.5 w-2.5 rounded-full bg-bull" aria-hidden />
        <span className="text-sm font-medium">API connected</span>
      </div>
      <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-1 text-sm">
        <dt className="text-muted">Service</dt>
        <dd className="font-mono">{state.version.name}</dd>
        <dt className="text-muted">Version</dt>
        <dd className="font-mono">{state.version.version}</dd>
        <dt className="text-muted">Environment</dt>
        <dd className="font-mono">{state.version.environment}</dd>
        <dt className="text-muted">API groups</dt>
        <dd className="font-mono">{state.meta.resource_groups.length}</dd>
      </dl>
    </div>
  );
}
