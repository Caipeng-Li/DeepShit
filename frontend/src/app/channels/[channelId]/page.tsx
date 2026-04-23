"use client";

import { useParams } from "next/navigation";
import { useMessages } from "@/hooks/use-messages";
import { useChannels } from "@/hooks/use-channels";
import { ChannelHeader } from "@/components/layout/channel-header";
import { MemberList } from "@/components/layout/member-list";
import { MessageList } from "@/components/chat/message-list";
import { MessageInput } from "@/components/chat/message-input";

export default function ChannelPage() {
  const params = useParams();
  const channelId = params?.channelId as string;
  const { channels, loading: channelsLoading } = useChannels();
  const { messages, loading, sendMessage } = useMessages(channelId);

  const channel = channels.find((c) => c.id === channelId);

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
        />
        <MessageList messages={messages} loading={loading} />
        <MessageInput onSend={sendMessage} />
      </div>
      <MemberList channelName={channel?.name} />
    </>
  );
}
