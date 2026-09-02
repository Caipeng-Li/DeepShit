"use client";

import { useState, useMemo } from "react";
import { useParams } from "next/navigation";
import { useMessages } from "@/hooks/use-messages";
import { useChannels } from "@/hooks/use-channels";
import { api } from "@/lib/api";
import { ChannelHeader } from "@/components/layout/channel-header";
import { MemberList } from "@/components/layout/member-list";
import { MessageList } from "@/components/chat/message-list";
import { MessageInput } from "@/components/chat/message-input";
import { FactoryProgress } from "@/components/chat/factory-progress";
import { RunHistoryButton, RunHistoryPanel } from "@/components/chat/run-history";
import { Button } from "@/components/ui/button";
import { FlaskConical, Trash2 } from "lucide-react";

const PROPOSAL_MARKER = "<!-- deepshit-proposal -->";
const FACTORY_AGENT_MESSAGE_TARGET = 5;

type FactoryStage = "idle" | "fetching" | "discussing" | "synthesizing" | "done";

function deriveFactoryStage(messages: { sender_type: string; sender_name?: string; content: string }[], factoryRunStarted: boolean): FactoryStage {
  if (!factoryRunStarted) return "idle";

  const lastPaperIndex = messages.findLastIndex(
    (m) => m.sender_type === "bot" && (m.sender_name || "") === "Channel Bot"
  );
  const hasProposalAfterPaper = messages.slice(lastPaperIndex + 1).some(
    (m) => m.content.startsWith(PROPOSAL_MARKER)
  );

  if (hasProposalAfterPaper) return "done";
  if (lastPaperIndex >= 0) {
    const agentMsgsAfterPaper = messages.slice(lastPaperIndex + 1).filter((m) => m.sender_type === "agent");
    return agentMsgsAfterPaper.length >= FACTORY_AGENT_MESSAGE_TARGET ? "synthesizing" : "discussing";
  }
  return "fetching";
}

export default function ChannelPage() {
  const params = useParams();
  const channelId = params?.channelId as string;
  const { channels, loading: channelsLoading } = useChannels();
  const { messages, loading, sendMessage, clearMessages } = useMessages(channelId);
  const [factoryRunStartIndex, setFactoryRunStartIndex] = useState<number | null>(null);
  const [clearingMessages, setClearingMessages] = useState(false);
  const [factoryError, setFactoryError] = useState<string | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);

  const channel = channels.find((c) => c.id === channelId);
  const isFactoryChannel = channel?.name === "idea-factory";

  const factoryStage = useMemo(
    () =>
      isFactoryChannel && factoryRunStartIndex !== null
        ? deriveFactoryStage(messages.slice(factoryRunStartIndex), true)
        : "idle",
    [messages, factoryRunStartIndex, isFactoryChannel]
  );
  const factoryRunning = factoryStage !== "idle" && factoryStage !== "done";

  const startIdeaFactory = async () => {
    if (!channelId || factoryRunning) return;
    setFactoryError(null);
    setFactoryRunStartIndex(messages.length);
    try {
      await api.startIdeaFactoryRun(channelId);
    } catch {
      setFactoryError("这轮没点着，检查后端或 arXiv 后再试。");
      setFactoryRunStartIndex(null);
    }
  };

  const resetFactoryMessages = async () => {
    if (!channelId || clearingMessages) return;
    setFactoryError(null);
    setClearingMessages(true);
    try {
      await clearMessages();
      setFactoryRunStartIndex(null);
    } catch {
      setFactoryError("清空失败，检查后端后再试。");
    } finally {
      setClearingMessages(false);
    }
  };

  return (
    <>
      <div className="flex h-full min-h-0 min-w-0 flex-1 flex-col">
        <ChannelHeader
          name={channel?.name || "loading"}
          description={channel?.description}
          topicFilter={channel?.topic_filter}
          moderationLevel={channel?.moderation_level}
          loading={channelsLoading && !channel}
          messageCount={messages.length}
          action={
            isFactoryChannel ? (
              <div className="flex min-h-[72px] flex-col gap-2 sm:flex-row">
                <Button
                  type="button"
                  onClick={startIdeaFactory}
                  disabled={factoryRunning}
                  size="lg"
                  className="h-full rounded-2xl bg-amber-300 px-4 text-zinc-950 hover:bg-amber-200"
                >
                  <FlaskConical className="size-4" />
                  {factoryRunning ? "Running..." : "Generate"}
                </Button>
                <RunHistoryButton onClick={() => setHistoryOpen(true)} />
                <Button
                  type="button"
                  onClick={resetFactoryMessages}
                  disabled={clearingMessages || !messages.length}
                  size="lg"
                  variant="outline"
                  className="h-full rounded-2xl border-white/10 bg-white/[0.03] px-4 text-zinc-200 hover:bg-white/[0.07]"
                >
                  <Trash2 className="size-4" />
                  {clearingMessages ? "Clearing" : "Clear"}
                </Button>
              </div>
            ) : undefined
          }
        />
        {isFactoryChannel && factoryStage !== "idle" && factoryStage !== "done" && (
          <FactoryProgress stage={factoryStage} />
        )}
        {factoryError && (
          <div className="border-b border-red-300/15 bg-red-400/10 px-5 py-2 text-sm text-red-100">
            {factoryError}
          </div>
        )}
        <MessageList messages={messages} loading={loading} />
        <MessageInput onSend={sendMessage} />
      </div>
      <MemberList channelName={channel?.name} />
      {historyOpen && <RunHistoryPanel onClose={() => setHistoryOpen(false)} />}
    </>
  );
}
