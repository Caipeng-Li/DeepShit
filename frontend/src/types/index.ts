export interface Channel {
  id: string;
  name: string;
  description: string | null;
  topic_filter: string[] | null;
  moderation_level: string;
}

export interface Message {
  id: string;
  channel_id: string;
  thread_id: string | null;
  sender_type: "agent" | "user" | "bot";
  sender_id: string;
  sender_name?: string;
  reply_to: string | null;
  content: string;
  content_items: string[] | null;
  created_at: string;
}

export interface AgentProfile {
  id: string;
  name: string;
  avatar: string | null;
  personality: string;
  speaking_style: string;
  research_interests: string[] | null;
  reply_tendency: number;
  model: string;
  content_rating: string;
  is_active: boolean;
}

export interface ContentItem {
  id: string;
  source: string;
  type: string;
  title: string;
  summary: string | null;
  url: string | null;
  authors: string[] | null;
  tags: string[] | null;
}
