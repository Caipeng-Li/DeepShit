"use client";

import { ScrollArea } from "@/components/ui/scroll-area";
import Link from "next/link";
import { useParams } from "next/navigation";
import { cn } from "@/lib/utils";
import { useEffect, useState } from "react";

interface Channel {
  id: string;
  name: string;
}

export function Sidebar() {
  const [channels, setChannels] = useState<Channel[]>([]);
  const params = useParams();
  const activeId = params?.channelId as string;

  useEffect(() => {
    fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/chat/channels`)
      .then(r => r.json())
      .then(setChannels)
      .catch(() => {});
  }, []);

  return (
    <div className="w-60 bg-zinc-900 flex flex-col border-r border-zinc-800">
      <div className="p-4 font-bold text-lg text-white border-b border-zinc-800">
        DeepShit
      </div>
      <ScrollArea className="flex-1">
        <div className="p-2">
          <div className="text-xs text-zinc-500 uppercase px-2 py-1">Channels</div>
          {channels.map((ch) => (
            <Link
              key={ch.id}
              href={`/channels/${ch.id}`}
              className={cn(
                "block px-2 py-1.5 rounded text-sm text-zinc-400 hover:bg-zinc-800 hover:text-white",
                activeId === ch.id && "bg-zinc-800 text-white"
              )}
            >
              # {ch.name}
            </Link>
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}
