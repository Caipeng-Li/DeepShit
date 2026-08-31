"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { RunSummary, RunDetail } from "@/types";
import { Button } from "@/components/ui/button";
import { History, X, ChevronLeft } from "lucide-react";

export function RunHistoryButton({ onClick }: { onClick: () => void }) {
  return (
    <Button
      type="button"
      onClick={onClick}
      size="lg"
      variant="outline"
      className="h-full rounded-2xl border-white/10 bg-white/[0.03] px-4 text-zinc-200 hover:bg-white/[0.07]"
    >
      <History className="size-4" />
      History
    </Button>
  );
}

export function RunHistoryPanel({ onClose }: { onClose: () => void }) {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selectedRun, setSelectedRun] = useState<RunDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    api
      .getRuns()
      .then((data) => {
        if (!cancelled) setRuns(data);
      })
      .catch(() => {
        if (!cancelled) setRuns([]);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const viewRun = async (runId: string) => {
    setLoading(true);
    try {
      const detail = await api.getRun(runId);
      setSelectedRun(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative ml-auto flex h-full w-full max-w-lg flex-col overflow-hidden bg-zinc-900 shadow-xl">
        <div className="flex items-center gap-2 border-b border-white/10 px-4 py-3">
          {selectedRun && (
            <button onClick={() => setSelectedRun(null)} className="text-zinc-400 hover:text-white">
              <ChevronLeft className="size-5" />
            </button>
          )}
          <h2 className="flex-1 text-lg font-semibold text-white">
            {selectedRun ? "Run Detail" : "History"}
          </h2>
          <button onClick={onClose} className="text-zinc-400 hover:text-white">
            <X className="size-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          {loading && <p className="text-sm text-zinc-400">Loading...</p>}
          {!loading && !selectedRun && <RunList runs={runs} onSelect={viewRun} />}
          {!loading && selectedRun && <RunDetailView run={selectedRun} />}
        </div>
      </div>
    </div>
  );
}

function RunList({ runs, onSelect }: { runs: RunSummary[]; onSelect: (id: string) => void }) {
  if (!runs.length) return <p className="text-sm text-zinc-500">No history yet.</p>;
  return (
    <div className="space-y-2">
      {runs.map((r) => (
        <button
          key={r.id}
          onClick={() => onSelect(r.id)}
          className="w-full rounded-lg border border-white/10 bg-white/[0.03] p-3 text-left hover:bg-white/[0.07]"
        >
          <p className="truncate text-sm font-medium text-white">{r.proposal_title || "Untitled"}</p>
          <p className="mt-1 truncate text-xs text-zinc-400">{r.paper_title}</p>
          <p className="mt-1 text-xs text-zinc-500">
            {r.timestamp ? new Date(r.timestamp).toLocaleString("zh-CN") : ""}
          </p>
        </button>
      ))}
    </div>
  );
}

function RunDetailView({ run }: { run: RunDetail }) {
  const metrics = run.proposal.score?.metrics;
  return (
    <div className="space-y-4">
      <div>
        <h3 className="text-base font-bold text-amber-300">{run.proposal.title}</h3>
        <p className="mt-1 text-sm italic text-zinc-300">{run.proposal.one_line_pitch}</p>
      </div>

      <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
        <p className="text-xs font-medium text-zinc-400">Seed Paper</p>
        <p className="mt-1 text-sm text-white">{run.seed_paper.title}</p>
        <p className="mt-0.5 text-xs text-zinc-500">{run.seed_paper.authors.join(", ")}</p>
      </div>

      {metrics && (
        <div className="grid grid-cols-2 gap-2">
          {Object.entries(metrics).map(([k, v]) => (
            <div key={k} className="rounded-md border border-white/10 bg-white/[0.03] px-2 py-1.5">
              <p className="text-xs text-zinc-400">{k}</p>
              <p className="text-sm font-semibold text-amber-200">
                {k.includes("率") || k.includes("概率") ? `${v}%` : `${v}/10`}
              </p>
            </div>
          ))}
        </div>
      )}

      <div>
        <p className="mb-2 text-xs font-medium text-zinc-400">Discussion ({run.discussion.length} msgs)</p>
        <div className="max-h-60 space-y-2 overflow-y-auto">
          {run.discussion.map((msg, i) => (
            <div key={i} className="rounded-md bg-white/[0.03] px-2 py-1.5">
              <span className="text-xs font-medium text-zinc-300">{msg.sender_name}</span>
              <p className="mt-0.5 text-xs text-zinc-400">{msg.content}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
