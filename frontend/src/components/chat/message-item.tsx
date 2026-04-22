"use client";

import { AgentAvatar } from "@/components/agents/agent-avatar";
import type { Message } from "@/types";
import { motion } from "framer-motion";

interface MessageItemProps {
  message: Message;
}

function formatTime(dateStr: string) {
  const d = new Date(dateStr);
  return d.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
}

export function MessageItem({ message }: MessageItemProps) {
  const senderName = message.sender_name || message.sender_type;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex gap-3 px-4 py-1 hover:bg-zinc-900/50 group"
    >
      <AgentAvatar name={senderName} />
      <div className="flex-1 min-w-0">
        <div className="flex items-baseline gap-2">
          <span className="font-semibold text-sm text-white">{senderName}</span>
          <span className="text-xs text-zinc-600">{formatTime(message.created_at)}</span>
        </div>
        <div className="text-sm text-zinc-300 whitespace-pre-wrap break-words">
          {message.content}
        </div>
      </div>
    </motion.div>
  );
}
