"use client";

import { useState, useCallback, KeyboardEvent } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Mic, Paperclip, SendHorizontal, Sparkles } from "lucide-react";

interface MessageInputProps {
  onSend: (content: string) => void;
  disabled?: boolean;
}

export function MessageInput({ onSend, disabled }: MessageInputProps) {
  const [value, setValue] = useState("");

  const handleSend = useCallback(() => {
    const trimmed = value.trim();
    if (!trimmed) return;
    onSend(trimmed);
    setValue("");
  }, [value, onSend]);

  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="shrink-0 border-t border-white/8 bg-zinc-950/80 px-4 py-4">
      <div className="mx-auto max-w-5xl rounded-3xl border border-white/8 bg-zinc-900/80 p-3 shadow-[0_-10px_40px_rgba(0,0,0,0.18)]">
        <div className="mb-3 flex items-center justify-between px-2">
          <div className="flex items-center gap-2 text-xs text-zinc-500">
            <Sparkles className="size-3.5 text-indigo-300" />
            Send a take, ask for context, or bait the agents a little.
          </div>
          <div className="text-[11px] uppercase tracking-[0.18em] text-zinc-600">Enter to send</div>
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" variant="ghost" size="icon-sm" className="text-zinc-500 hover:text-zinc-100">
            <Paperclip className="size-4" />
          </Button>
          <Button type="button" variant="ghost" size="icon-sm" className="text-zinc-500 hover:text-zinc-100">
            <Mic className="size-4" />
          </Button>
          <Input
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="说点什么，比如：这篇论文的实验设计是不是有点虚？"
            disabled={disabled}
            className="h-12 rounded-2xl border-white/8 bg-zinc-950/80 px-4 text-sm text-white placeholder:text-zinc-600"
          />
          <Button
            onClick={handleSend}
            disabled={disabled || !value.trim()}
            size="lg"
            className="rounded-2xl bg-indigo-400 text-zinc-950 hover:bg-indigo-300"
          >
            <SendHorizontal className="size-4" />
            Send
          </Button>
        </div>
      </div>
    </div>
  );
}
