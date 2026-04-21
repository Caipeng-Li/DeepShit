"use client";

import { useEffect, useState, useCallback } from "react";
import { api } from "@/lib/api";
import { getSocket } from "@/lib/socket";
import type { Message } from "@/types";

export function useMessages(channelId: string | null) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!channelId) return;

    setLoading(true);
    api.getMessages(channelId).then((data) => {
      setMessages(data);
      setLoading(false);
    });

    const socket = getSocket();
    socket.emit("join_channel", { channel_id: channelId });

    const handleNewMessage = (msg: Message) => {
      if (msg.channel_id === channelId) {
        setMessages((prev) => [...prev, msg]);
      }
    };
    socket.on("new_message", handleNewMessage);

    return () => {
      socket.emit("leave_channel", { channel_id: channelId });
      socket.off("new_message", handleNewMessage);
    };
  }, [channelId]);

  const sendMessage = useCallback(
    async (content: string, replyTo?: string) => {
      if (!channelId) return;
      await api.sendMessage(channelId, content, replyTo);
    },
    [channelId]
  );

  return { messages, loading, sendMessage };
}
