"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Channel } from "@/types";

export function useChannels() {
  const [channels, setChannels] = useState<Channel[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getChannels().then((data) => {
      setChannels(data);
      setLoading(false);
    });
  }, []);

  return { channels, loading };
}
