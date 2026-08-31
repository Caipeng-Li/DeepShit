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

    const socket = getSocket();
    const handleNewMessage = (msg: Message) => {
      if (msg.channel_id === channelId) {
        setMessages((prev) => [...prev, msg]);
      }
    };

    let active = true;

    const loadMessages = async () => {
      setLoading(true);
      try {
        const data = await api.getMessages(channelId);
        if (active) {
          setMessages(data);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    const joinChannel = () => {
      socket.emit("join_channel", { channel_id: channelId });
    };

    void loadMessages();

    socket.on("new_message", handleNewMessage);
    if (socket.connected) {
      joinChannel();
    } else {
      socket.once("connect", joinChannel);
    }

    return () => {
      active = false;
      socket.emit("leave_channel", { channel_id: channelId });
      socket.off("new_message", handleNewMessage);
      socket.off("connect", joinChannel);
    };
  }, [channelId]);

  const sendMessage = useCallback(
    async (content: string, replyTo?: string) => {
      if (!channelId) return;
      await api.sendMessage(channelId, content, replyTo);
    },
    [channelId]
  );

  const clearMessages = useCallback(async () => {
    if (!channelId) return;
    await api.clearChannelMessages(channelId);
    setMessages([]);
  }, [channelId]);

  return { messages, loading, sendMessage, clearMessages };
}
