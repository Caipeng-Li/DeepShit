"use client";

import { useEffect, useState } from "react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";

interface Agent {
  id: string;
  name: string;
  is_active: boolean;
}

export function MemberList() {
  const [agents, setAgents] = useState<Agent[]>([]);

  useEffect(() => {
    fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/admin/agents`)
      .then(r => r.json())
      .then(setAgents)
      .catch(() => {});
  }, []);

  return (
    <div className="w-60 bg-zinc-900 border-l border-zinc-800 p-3">
      <div className="text-xs text-zinc-500 uppercase mb-2">Members — {agents.length}</div>
      <div className="space-y-2">
        {agents.map((agent) => (
          <div key={agent.id} className="flex items-center gap-2 px-1 py-1 rounded hover:bg-zinc-800 cursor-pointer">
            <Avatar className="h-8 w-8">
              <AvatarFallback className="bg-indigo-600 text-white text-xs">
                {agent.name.slice(0, 2)}
              </AvatarFallback>
            </Avatar>
            <div>
              <div className="text-sm text-zinc-300">{agent.name}</div>
              <div className="text-xs text-zinc-600">
                {agent.is_active ? "online" : "offline"}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
