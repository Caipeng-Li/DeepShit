"use client";

import { AgentAvatar } from "@/components/agents/agent-avatar";
import type { Message } from "@/types";
import { motion } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import { PaperCard } from "./paper-card";
import { cn } from "@/lib/utils";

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

export function MessageItem({ message, isCompact }: MessageItemProps) {
  const senderName = message.sender_name || message.sender_type;
  const tone = getSenderTone(message);
  const paperCard = message.sender_type === "bot" ? parsePaperCard(message.content) : null;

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
          <div className="mt-2 whitespace-pre-wrap break-words text-sm leading-7 text-zinc-300">
            {message.content}
          </div>
          {paperCard && <PaperCard paper={paperCard} />}
        </div>
      </div>
    </motion.div>
  );
}
