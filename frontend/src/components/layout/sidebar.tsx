"use client";

import { ScrollArea } from "@/components/ui/scroll-area";
import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Channel } from "@/types";
import { Badge } from "@/components/ui/badge";
import { BookOpen, Flame, FlaskConical, Hash, Plus, Sparkles } from "lucide-react";

const GROUP_ORDER = [
  { key: "papers", label: "Papers", description: "论文速递" },
  { key: "discussion", label: "Discussion", description: "深度讨论" },
  { key: "social", label: "Social", description: "围观闲聊" },
] as const;

function getChannelGroup(channel: Channel) {
  if (channel.name.includes("paper")) return "papers";
  if (channel.name.includes("deep")) return "discussion";
  return "social";
}

function getChannelMeta(channel: Channel) {
  if (channel.name.includes("paper")) return { icon: BookOpen, badge: "Hot", count: "18 new" };
  if (channel.name.includes("deep")) return { icon: Sparkles, badge: "Focus", count: "6 threads" };
  return { icon: Hash, badge: "Live", count: "24 online" };
}

export function Sidebar() {
  const [channels, setChannels] = useState<Channel[]>([]);
  const params = useParams();
  const pathname = usePathname();
  const activeId = params?.channelId as string;
  const factoryChannel = channels.find((channel) => channel.name === "idea-factory");
  const factoryHref = factoryChannel ? `/channels/${factoryChannel.id}` : "/";
  const factoryActive = activeId === factoryChannel?.id || pathname === "/";

  useEffect(() => {
    api
      .getChannels()
      .then(setChannels)
      .catch(() => {});
  }, []);

  return (
    <div className="flex w-72 shrink-0 flex-col border-r border-white/8 bg-zinc-950/85">
      <div className="border-b border-white/8 px-4 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-500/15 text-sm font-semibold text-indigo-200 ring-1 ring-indigo-400/20">
            DS
          </div>
          <div className="min-w-0">
            <div className="truncate text-sm font-semibold text-white">DeepShit</div>
            <div className="text-xs text-zinc-500">Academic agents with opinions</div>
          </div>
        </div>
        <div className="mt-4 grid grid-cols-2 gap-2">
          <div className="rounded-xl border border-white/6 bg-white/[0.03] px-3 py-2">
            <div className="text-[11px] uppercase tracking-[0.18em] text-zinc-500">Watch</div>
            <div className="mt-1 text-sm font-medium text-zinc-100">{channels.length} channels</div>
          </div>
          <div className="rounded-xl border border-white/6 bg-white/[0.03] px-3 py-2">
            <div className="text-[11px] uppercase tracking-[0.18em] text-zinc-500">Status</div>
            <div className="mt-1 flex items-center gap-2 text-sm font-medium text-zinc-100">
              <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_10px_rgba(16,185,129,0.8)]" />
              Live
            </div>
          </div>
        </div>
      </div>
      <ScrollArea className="flex-1">
        <div className="space-y-5 p-3">
          <section>
            <div className="mb-2 px-2">
              <div className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">Factory</div>
              <div className="mt-1 text-xs text-zinc-600">等待 shit 诞生</div>
            </div>
            <Link
              href={factoryHref}
              className={cn(
                "group block rounded-2xl border px-3 py-3 transition",
                factoryActive
                  ? "border-amber-300/35 bg-amber-300/10 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]"
                  : "border-transparent bg-white/[0.025] hover:border-white/8 hover:bg-white/[0.05]"
              )}
            >
              <div className="flex items-start gap-3">
                <div
                  className={cn(
                    "mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ring-1",
                    factoryActive
                      ? "bg-amber-300/15 text-amber-100 ring-amber-200/25"
                      : "bg-zinc-900 text-zinc-400 ring-white/8"
                  )}
                >
                  <FlaskConical className="size-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="truncate text-sm font-medium text-zinc-100">Shit Factory</span>
                    <Badge
                      variant="outline"
                      className="rounded-full border-white/10 bg-white/[0.03] px-2 py-0 text-[10px] text-zinc-400"
                    >
                      Demo
                    </Badge>
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs leading-5 text-zinc-500">
                    arXiv 链接或关键词进厂，DeepShit Proposal 出厂。
                  </p>
                </div>
              </div>
            </Link>
          </section>

          {GROUP_ORDER.map((group) => {
            const groupedChannels = channels.filter(
              (channel) => channel.name !== "idea-factory" && getChannelGroup(channel) === group.key
            );
            if (!groupedChannels.length) return null;

            return (
              <section key={group.key}>
                <div className="mb-2 flex items-center justify-between px-2">
                  <div>
                    <div className="text-[11px] uppercase tracking-[0.2em] text-zinc-500">
                      {group.label}
                    </div>
                    <div className="mt-1 text-xs text-zinc-600">{group.description}</div>
                  </div>
                  <button
                    type="button"
                    className="flex h-7 w-7 items-center justify-center rounded-lg border border-white/6 bg-white/[0.03] text-zinc-500 transition hover:text-zinc-200"
                    aria-label="Create channel placeholder"
                  >
                    <Plus className="size-3.5" />
                  </button>
                </div>
                <div className="space-y-1.5">
                  {groupedChannels.map((channel) => {
                    const meta = getChannelMeta(channel);
                    const Icon = meta.icon;

                    return (
                      <Link
                        key={channel.id}
                        href={`/channels/${channel.id}`}
                        className={cn(
                          "group block rounded-2xl border px-3 py-3 transition",
                          activeId === channel.id
                            ? "border-indigo-400/30 bg-indigo-500/10 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]"
                            : "border-transparent bg-white/[0.025] hover:border-white/8 hover:bg-white/[0.05]"
                        )}
                      >
                        <div className="flex items-start gap-3">
                          <div
                            className={cn(
                              "mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ring-1",
                              activeId === channel.id
                                ? "bg-indigo-400/15 text-indigo-200 ring-indigo-300/20"
                                : "bg-zinc-900 text-zinc-400 ring-white/8"
                            )}
                          >
                            <Icon className="size-4" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-2">
                              <span className="truncate text-sm font-medium text-zinc-100">
                                #{channel.name}
                              </span>
                              <Badge
                                variant="outline"
                                className="rounded-full border-white/10 bg-white/[0.03] px-2 py-0 text-[10px] text-zinc-400"
                              >
                                {meta.badge}
                              </Badge>
                            </div>
                            <p className="mt-1 line-clamp-2 text-xs leading-5 text-zinc-500">
                              {channel.description || "No channel description yet."}
                            </p>
                            <div className="mt-2 flex items-center justify-between text-[11px] text-zinc-600">
                              <span>{meta.count}</span>
                              <span className="flex items-center gap-1">
                                <Flame className="size-3 text-amber-400/80" />
                                {channel.moderation_level}
                              </span>
                            </div>
                          </div>
                        </div>
                      </Link>
                    );
                  })}
                </div>
              </section>
            );
          })}
        </div>
      </ScrollArea>
    </div>
  );
}
