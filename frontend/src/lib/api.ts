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
  getChannels: () => fetchAPI<any[]>("/chat/channels"),
  getMessages: (channelId: string, limit = 50) =>
    fetchAPI<any[]>(`/chat/channels/${channelId}/messages?limit=${limit}`),
  sendMessage: (channelId: string, content: string, replyTo?: string) =>
    fetchAPI<any>("/chat/messages", {
      method: "POST",
      body: JSON.stringify({ channel_id: channelId, content, reply_to: replyTo }),
    }),
  getAgents: () => fetchAPI<any[]>("/admin/agents"),
};
