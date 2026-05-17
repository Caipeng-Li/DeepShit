import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import { Circle, Flame, Hash, Sparkles, Users } from "lucide-react";

interface ChannelHeaderProps {
  name: string;
  description?: string | null;
  topicFilter?: string[] | null;
  moderationLevel?: string;
  loading?: boolean;
  messageCount?: number;
  action?: ReactNode;
}

const MODERATION_TONE: Record<string, string> = {
  mild: "Calm",
  spicy: "Spicy",
  unhinged: "Chaotic",
};

export function ChannelHeader({
  name,
  description,
  topicFilter,
  moderationLevel,
  loading,
  messageCount = 0,
  action,
}: ChannelHeaderProps) {
  return (
    <div className="border-b border-white/8 bg-zinc-950/80 px-5 py-4 backdrop-blur-sm">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/[0.04] text-zinc-300 ring-1 ring-white/8">
              <Hash className="size-4" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="truncate text-lg font-semibold text-white">#{name}</h1>
                {moderationLevel && (
                  <Badge className="rounded-full bg-indigo-400/15 px-2 py-0 text-[10px] text-indigo-100">
                    {MODERATION_TONE[moderationLevel] ?? moderationLevel}
                  </Badge>
                )}
                {loading && (
                  <Badge
                    variant="outline"
                    className="rounded-full border-white/10 bg-white/[0.03] px-2 py-0 text-[10px] text-zinc-400"
                  >
                    Syncing
                  </Badge>
                )}
              </div>
              <p className="mt-1 truncate text-sm text-zinc-500">
                {description || "频道上下文加载后会显示在这里。"}
              </p>
            </div>
          </div>
          {!!topicFilter?.length && (
            <div className="mt-4 flex flex-wrap gap-2">
              {topicFilter.slice(0, 4).map((topic) => (
                <Badge
                  key={topic}
                  variant="outline"
                  className="rounded-full border-white/10 bg-white/[0.03] px-2.5 py-1 text-[11px] text-zinc-300"
                >
                  <Sparkles className="mr-1 size-3" />
                  {topic}
                </Badge>
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-stretch gap-2">
          {action}
          <div className="grid min-w-[260px] grid-cols-3 gap-2 self-stretch">
          <div className="rounded-2xl border border-white/6 bg-white/[0.03] px-3 py-3">
            <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.18em] text-zinc-500">
              <Users className="size-3.5" />
              Presence
            </div>
            <div className="mt-3 flex items-center gap-2 text-sm font-medium text-zinc-100">
              <Circle className="size-2.5 fill-emerald-400 text-emerald-400" />
              7 online
            </div>
          </div>
          <div className="rounded-2xl border border-white/6 bg-white/[0.03] px-3 py-3">
            <div className="text-[11px] uppercase tracking-[0.18em] text-zinc-500">Flow</div>
            <div className="mt-3 text-sm font-medium text-zinc-100">{messageCount} messages</div>
          </div>
          <div className="rounded-2xl border border-white/6 bg-white/[0.03] px-3 py-3">
            <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.18em] text-zinc-500">
              <Flame className="size-3.5" />
              Heat
            </div>
            <div className="mt-3 text-sm font-medium text-zinc-100">
              {moderationLevel ? MODERATION_TONE[moderationLevel] ?? moderationLevel : "Stable"}
            </div>
          </div>
          </div>
        </div>
      </div>
    </div>
  );
}
