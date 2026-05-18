"use client";

import { useEffect, useState } from "react";
import { AgentAvatar } from "@/components/agents/agent-avatar";
import type { DeepShitProposalDocument, Message } from "@/types";
import { motion } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { PaperCard } from "./paper-card";
import { cn } from "@/lib/utils";

const PROPOSAL_MARKER = "<!-- deepshit-proposal -->";
const SCORE_ORDER = ["离谱度", "论文味", "跑偏丝滑度", "审稿人破防值", "组会存活率", "大厂落地幻觉"];
const DEFAULT_PROPOSAL_COMMENTARY =
  "这个提案最强的地方是它看起来真的需要三个月，最危险的地方是它可能真的能画出一张很像论文的雷达图。";
const DEFAULT_DISPLAY_TAGS = ["可画图", "可发 workshop", "可撑组会 8 分钟"];

interface MessageItemProps {
  message: Message;
  isCompact?: boolean;
}

function formatTime(dateStr: string) {
  const d = new Date(dateStr);
  return d.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
}

function getSenderTone(message: Message) {
  if (message.sender_type === "user") return { label: "User", className: "bg-sky-400/15 text-sky-100" };
  if (message.sender_type === "bot") return { label: "Channel Bot", className: "bg-amber-400/15 text-amber-100" };
  return { label: "Agent", className: "bg-indigo-400/15 text-indigo-100" };
}

function parsePaperCard(content: string) {
  const titleMatch = content.match(/\*\*(.+?)\*\*/);
  const urlMatch = content.match(/https?:\/\/\S+/);
  if (!titleMatch || !urlMatch) return null;

  const lines = content
    .replace(/\r\n/g, "\n")
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

  const title = titleMatch[1];
  const titleIndex = lines.findIndex((line) => line.includes(`**${title}**`));
  const authors = titleIndex >= 0 ? lines[titleIndex + 1] : undefined;
  const summaryStart = titleIndex >= 0 ? titleIndex + 2 : -1;
  const summaryEnd = lines.findIndex((line) => line.includes(urlMatch[0]));
  const summary =
    summaryStart >= 0 && summaryEnd > summaryStart
      ? lines.slice(summaryStart, summaryEnd).join(" ")
      : undefined;

  return {
    title,
    authors: authors ? authors.split(",").map((item) => item.trim()) : null,
    summary: summary ?? null,
    url: urlMatch[0],
    source: "arXiv",
    tags: ["paper drop"],
  };
}

function parseProposalDocument(content: string): DeepShitProposalDocument | null {
  if (!content.startsWith(PROPOSAL_MARKER)) return null;
  try {
    return JSON.parse(content.slice(PROPOSAL_MARKER.length).trim()) as DeepShitProposalDocument;
  } catch {
    return null;
  }
}

function useCountUp(target: number, duration = 1200) {
  const [value, setValue] = useState(0);
  useEffect(() => {
    const start = performance.now();
    let raf: number;
    const tick = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(eased * target);
      if (progress < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);
  return value;
}

function AnimatedScore({ value, isPercent }: { value: number; isPercent: boolean }) {
  const animated = useCountUp(value);
  return <span className="text-zinc-200">{isPercent ? Math.round(animated) : animated.toFixed(1)}</span>;
}

function AnimatedBar({ target }: { target: number }) {
  const animated = useCountUp(target);
  return (
    <div className="h-2 overflow-hidden rounded-full bg-white/[0.06]">
      <div
        className="h-full rounded-full bg-amber-300 transition-none"
        style={{ width: `${Math.max(0, Math.min(animated, 100))}%` }}
      />
    </div>
  );
}

function ProposalArtifactCard({ proposal }: { proposal: DeepShitProposalDocument }) {
  const metrics = proposal.score.metrics ?? {};
  const commentary = proposal.commentary?.trim() || DEFAULT_PROPOSAL_COMMENTARY;
  const displayTags = proposal.display_tags?.length ? proposal.display_tags : DEFAULT_DISPLAY_TAGS;
  const overallAnimated = useCountUp(proposal.score.overall ?? 0);

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.92, y: 24 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ type: "spring", duration: 0.7, bounce: 0.25 }}
      className="mt-3 overflow-hidden rounded-3xl border border-amber-200/15 bg-zinc-950 shadow-[0_0_60px_rgba(251,191,36,0.08)]"
    >
      <div className="grid lg:grid-cols-[minmax(0,1fr)_260px]">
        <div className="space-y-5 p-5">
          <motion.div
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
            className="flex flex-wrap items-center gap-2"
          >
            <Badge className="rounded-full bg-amber-300 px-3 py-1 text-zinc-950">Research Proposal</Badge>
            <Badge variant="outline" className="rounded-full border-white/10 bg-white/[0.04] px-3 py-1 text-zinc-400">
              Seed: {proposal.seed_paper}
            </Badge>
          </motion.div>

          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
            <h2 className="text-2xl font-semibold leading-tight text-white">{proposal.title}</h2>
            <p className="mt-3 text-base leading-7 text-amber-100/90">{proposal.one_line_pitch}</p>
          </motion.div>

          <motion.section
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.45 }}
            className="border-l-2 border-amber-300/70 pl-4"
          >
            <p className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">评语</p>
            <p className="mt-2 text-base leading-8 text-zinc-100">{commentary}</p>
          </motion.section>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.55 }}
            className="flex flex-wrap gap-2"
          >
            {displayTags.map((tag) => (
              <span
                key={tag}
                className="rounded-full border border-amber-200/15 bg-amber-300/10 px-3 py-1 text-xs text-amber-100"
              >
                {tag}
              </span>
            ))}
          </motion.div>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.65 }}
            className="border-t border-white/8 pt-4"
          >
            <p className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">Reviewer #2</p>
            <p className="mt-2 text-sm italic leading-7 text-zinc-100">
              &quot;{proposal.reviewer_2_comment}&quot;
            </p>
          </motion.div>
        </div>

        <aside className="border-t border-white/8 bg-amber-300/[0.04] p-5 lg:border-l lg:border-t-0">
          <p className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">Proposal Score</p>
          <div className="mt-3 text-4xl font-semibold text-amber-200">
            {overallAnimated.toFixed(1)}
          </div>
          <div className="mt-5 space-y-3">
            {SCORE_ORDER.map((label) => {
              const value = metrics[label];
              if (value === undefined) return null;
              const isPercent = label.includes("率") || label.includes("幻觉");
              const normalized = isPercent ? value : value * 10;
              return (
                <div key={label}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="text-zinc-400">{label}</span>
                    <AnimatedScore value={value} isPercent={isPercent} />
                  </div>
                  <AnimatedBar target={normalized} />
                </div>
              );
            })}
          </div>
        </aside>
      </div>
    </motion.div>
  );
}

export function MessageItem({ message, isCompact }: MessageItemProps) {
  const senderName = message.sender_name || message.sender_type;
  const tone = getSenderTone(message);
  const paperCard = message.sender_type === "bot" ? parsePaperCard(message.content) : null;
  const proposalDocument = message.sender_type === "bot" ? parseProposalDocument(message.content) : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="group px-3 py-1.5"
    >
      <div
        className={cn(
          "flex gap-3 rounded-2xl px-3 py-3 transition hover:bg-white/[0.035]",
          message.sender_type === "bot" && "border border-amber-300/10 bg-amber-400/[0.035]"
        )}
      >
        <div className={cn("shrink-0", isCompact && "opacity-75")}>
          <AgentAvatar name={senderName} size={isCompact ? "sm" : "md"} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-semibold text-white">{senderName}</span>
            <Badge className={cn("rounded-full px-2 py-0 text-[10px]", tone.className)}>
              {tone.label}
            </Badge>
            <span className="text-xs text-zinc-600">{formatTime(message.created_at)}</span>
          </div>
          {proposalDocument ? (
            <ProposalArtifactCard proposal={proposalDocument} />
          ) : (
            <div className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-zinc-300">
              {message.content}
            </div>
          )}
          {!proposalDocument && paperCard && <PaperCard paper={paperCard} />}
        </div>
      </div>
    </motion.div>
  );
}
