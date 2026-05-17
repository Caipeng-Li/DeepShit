"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FlaskConical } from "lucide-react";
import { useChannels } from "@/hooks/use-channels";

export default function Home() {
  const router = useRouter();
  const { channels, loading } = useChannels();
  const factoryChannel = channels.find((channel) => channel.name === "idea-factory");

  useEffect(() => {
    if (factoryChannel) {
      router.replace(`/channels/${factoryChannel.id}`);
    }
  }, [factoryChannel, router]);

  return (
    <div className="flex min-h-0 flex-1 items-center justify-center p-8">
      <div className="max-w-md rounded-3xl border border-white/8 bg-zinc-900/75 p-6 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-300/15 text-amber-100 ring-1 ring-amber-200/20">
          <FlaskConical className="size-5" />
        </div>
        <h1 className="mt-5 text-xl font-semibold text-white">
          {loading ? "Loading idea-factory" : "idea-factory channel not found"}
        </h1>
        {!loading && !factoryChannel && (
          <p className="mt-3 text-sm leading-6 text-zinc-500">
            Run the seed script to create the demo channel, then open it from the sidebar.
          </p>
        )}
        {!!channels.length && !factoryChannel && (
          <Link
            href={`/channels/${channels[0].id}`}
            className="mt-5 inline-flex rounded-2xl bg-indigo-400 px-4 py-2 text-sm font-medium text-zinc-950 hover:bg-indigo-300"
          >
            Open first channel
          </Link>
        )}
      </div>
    </div>
  );
}
