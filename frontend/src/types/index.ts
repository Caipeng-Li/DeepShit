export interface AgentSummary {
  id: string;
  name: string;
  avatar: string | null;
  is_active: boolean;
}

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

export interface AgentProfile extends AgentSummary {
  personality: string;
  speaking_style: string;
  research_interests: string[] | null;
  reply_tendency: number;
  model: string;
  api_key: string | null;
  api_base_url: string | null;
  content_rating: string;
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

export interface IdeaFactoryRunStarted {
  channel_id: string;
  paper_title: string;
}

export interface DeepShitProposalDocument {
  title: string;
  one_line_pitch: string;
  seed_paper: string;
  abstract?: string;
  core_idea?: string;
  method?: string[];
  evaluation_plan?: string[];
  fake_experiments?: string[];
  why_reviewers_might_buy_it: string;
  limitations?: string;
  why_it_is_deepshit?: string;
  reviewer_2_comment: string;
  commentary?: string;
  display_tags?: string[];
  score: {
    overall?: number;
    metrics?: Record<string, number>;
    verdict?: string;
  };
}

export interface RunSummary {
  id: string;
  timestamp: string;
  paper_title: string | null;
  proposal_title: string | null;
}

export interface RunDetail {
  id: string;
  timestamp: string;
  seed_paper: {
    title: string;
    authors: string[];
    url: string;
    summary: string;
  };
  discussion: {
    sender_name: string;
    sender_type: string;
    content: string;
    created_at: string | null;
  }[];
  proposal: DeepShitProposalDocument;
}
