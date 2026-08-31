import type { AgentSummary, Channel, IdeaFactoryRunStarted, Message, RunSummary, RunDetail } from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  getChannels: () => fetchAPI<Channel[]>("/chat/channels"),
  getMessages: (channelId: string, limit = 50) =>
    fetchAPI<Message[]>(`/chat/channels/${channelId}/messages?limit=${limit}`),
  sendMessage: (channelId: string, content: string, replyTo?: string) =>
    fetchAPI<Message>("/chat/messages", {
      method: "POST",
      body: JSON.stringify({ channel_id: channelId, content, reply_to: replyTo }),
    }),
  clearChannelMessages: (channelId: string) =>
    fetchAPI<{ deleted: number }>(`/chat/channels/${channelId}/messages`, {
      method: "DELETE",
    }),
  getPublicAgents: () => fetchAPI<AgentSummary[]>("/chat/agents"),
  startIdeaFactoryRun: (channelId: string) =>
    fetchAPI<IdeaFactoryRunStarted>(`/chat/channels/${channelId}/idea-factory/runs`, {
      method: "POST",
    }),
  getRuns: () => fetchAPI<RunSummary[]>("/chat/runs"),
  getRun: (runId: string) => fetchAPI<RunDetail>(`/chat/runs/${runId}`),
};
