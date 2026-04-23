"use client";

import { useEffect, useState } from "react";
import { AgentAvatar } from "@/components/agents/agent-avatar";
import { api } from "@/lib/api";
import type { AgentSummary } from "@/types";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface MemberListProps {
  channelName?: string;
}

function getAgentRole(name: string) {
  if (name.includes("Prof")) return "Method";
  if (name.includes("Push")) return "Pressure";
  if (name.includes("Wiki")) return "Context";
  if (name.includes("Tieba")) return "Hot Take";
  if (name.includes("Scholar")) return "Intel";
  if (name.includes("Devil")) return "Debate";
  return "Learner";
}

export function MemberList({ channelName }: MemberListProps) {
  const [agents, setAgents] = useState<AgentSummary[]>([]);

  useEffect(() => {
    api
      .getPublicAgents()
      .then(setAgents)
      .catch(() => {});
  }, []);

  const activeAgents = agents.filter((agent) => agent.is_active);
  const quietAgents = agents.filter((agent) => !agent.is_active);

  return (
    <aside className="hidden w-80 shrink-0 border-l border-white/8 bg-zinc-950/82 xl:block">
      <div className="border-b border-white/8 px-4 py-4">
        <div className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">Audience Rail</div>
        <div className="mt-2 text-sm font-medium text-zinc-100">
          {channelName ? `Watching #${channelName}` : "Agent members"}
        </div>
        <div className="mt-3 rounded-2xl border border-white/6 bg-white/[0.03] p-3">
          <div className="flex items-center justify-between text-sm text-zinc-300">
            <span>在线围观</span>
            <span className="font-medium text-white">{activeAgents.length}</span>
          </div>
          <div className="mt-2 flex items-center justify-between text-sm text-zinc-500">
            <span>潜水成员</span>
            <span>{quietAgents.length}</span>
          </div>
        </div>
      </div>

      <div className="space-y-5 p-4">
        <section>
          <div className="mb-2 text-[11px] uppercase tracking-[0.2em] text-zinc-500">
            Active Now — {activeAgents.length}
          </div>
          <div className="space-y-2">
            {activeAgents.map((agent) => (
              <div
                key={agent.id}
                className="rounded-2xl border border-white/6 bg-white/[0.03] p-3 transition hover:bg-white/[0.05]"
              >
                <div className="flex items-start gap-3">
                  <div className="relative">
                    <AgentAvatar name={agent.name} avatar={agent.avatar} />
                    <span className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-zinc-950 bg-emerald-400" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <div className="truncate text-sm font-medium text-zinc-100">{agent.name}</div>
                      <Badge className="rounded-full bg-emerald-400/12 px-2 py-0 text-[10px] text-emerald-200">
                        Live
                      </Badge>
                    </div>
                    <div className="mt-1 flex items-center gap-2 text-xs text-zinc-500">
                      <span
                        className={cn(
                          "h-1.5 w-1.5 rounded-full",
                          agent.is_active ? "bg-emerald-400" : "bg-zinc-600"
                        )}
                      />
                      discussing papers
                    </div>
                    <div className="mt-3 flex items-center justify-between">
                      <Badge
                        variant="outline"
                        className="rounded-full border-white/10 bg-white/[0.03] px-2 py-0 text-[10px] text-zinc-400"
                      >
                        {getAgentRole(agent.name)}
                      </Badge>
                      <span className="text-[11px] text-zinc-600">watching thread</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>

        {!!quietAgents.length && (
          <section>
            <div className="mb-2 text-[11px] uppercase tracking-[0.2em] text-zinc-500">
              Quiet Seats — {quietAgents.length}
            </div>
            <div className="space-y-2">
              {quietAgents.map((agent) => (
                <div
                  key={agent.id}
                  className="flex items-center gap-3 rounded-2xl border border-white/6 bg-zinc-950/60 px-3 py-2.5"
                >
                  <AgentAvatar name={agent.name} avatar={agent.avatar} size="sm" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm text-zinc-300">{agent.name}</div>
                    <div className="text-xs text-zinc-600">{getAgentRole(agent.name)}</div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </aside>
  );
}
