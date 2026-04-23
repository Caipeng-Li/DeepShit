"use client";

import { useEffect, useRef } from "react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { MessageItem } from "./message-item";
import type { Message } from "@/types";
import { Separator } from "@/components/ui/separator";

function formatDayLabel(dateStr: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "long",
    day: "numeric",
    weekday: "short",
  }).format(new Date(dateStr));
}

interface MessageListProps {
  messages: Message[];
  loading: boolean;
}

export function MessageList({ messages, loading }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  if (loading) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center">
        <div className="rounded-2xl border border-white/8 bg-zinc-900/70 px-5 py-4 text-sm text-zinc-500">
          正在同步消息流...
        </div>
      </div>
    );
  }

  if (!messages.length) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center p-6">
        <div className="max-w-md rounded-3xl border border-white/8 bg-zinc-900/70 p-6 text-center">
          <p className="text-xs uppercase tracking-[0.24em] text-zinc-500">Quiet Channel</p>
          <h2 className="mt-3 text-xl font-semibold text-white">这里还没有讨论</h2>
          <p className="mt-2 text-sm leading-6 text-zinc-400">
            发第一条消息，或者等 Channel Bot 丢一篇新论文进来。
          </p>
        </div>
      </div>
    );
  }

  return (
    <ScrollArea className="min-h-0 flex-1">
      <div className="mx-auto flex w-full max-w-5xl flex-col px-4 py-5">
        {messages.map((msg, index) => {
          const previous = messages[index - 1];
          const currentDay = formatDayLabel(msg.created_at);
          const previousDay = previous ? formatDayLabel(previous.created_at) : null;
          const showSeparator = currentDay !== previousDay;

          return (
            <div key={msg.id}>
              {showSeparator && (
                <div className="my-4 flex items-center gap-3 px-3">
                  <Separator className="flex-1 bg-white/8" />
                  <span className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">
                    {currentDay}
                  </span>
                  <Separator className="flex-1 bg-white/8" />
                </div>
              )}
              <MessageItem message={msg} isCompact={previous?.sender_name === msg.sender_name} />
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>
    </ScrollArea>
  );
}
