"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";
import { FlaskConical, MessageSquare, Search, Sparkles } from "lucide-react";

type FactoryStage = "fetching" | "discussing" | "synthesizing";

const STAGES: { key: FactoryStage; label: string; icon: typeof Search }[] = [
  { key: "fetching", label: "抓取论文", icon: Search },
  { key: "discussing", label: "Agent 讨论中", icon: MessageSquare },
  { key: "synthesizing", label: "生成 Proposal", icon: Sparkles },
];

const ORDER: Record<FactoryStage, number> = { fetching: 0, discussing: 1, synthesizing: 2 };

export function FactoryProgress({ stage }: { stage: FactoryStage }) {
  const activeIndex = ORDER[stage];

  return (
    <div className="border-b border-amber-300/10 bg-amber-400/[0.04] px-5 py-3">
      <div className="mx-auto flex max-w-2xl items-center gap-1">
        {STAGES.map((s, i) => {
          const Icon = s.icon;
          const isActive = i === activeIndex;
          const isDone = i < activeIndex;
          return (
            <div key={s.key} className="flex flex-1 items-center gap-1">
              <div
                className={cn(
                  "flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium transition-colors",
                  isActive && "bg-amber-300/15 text-amber-200",
                  isDone && "text-amber-300/60",
                  !isActive && !isDone && "text-zinc-600"
                )}
              >
                {isActive ? (
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                  >
                    <FlaskConical className="size-3.5" />
                  </motion.div>
                ) : (
                  <Icon className="size-3.5" />
                )}
                {s.label}
              </div>
              {i < STAGES.length - 1 && (
                <div
                  className={cn(
                    "mx-1 h-px flex-1",
                    isDone ? "bg-amber-300/40" : "bg-white/8"
                  )}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
