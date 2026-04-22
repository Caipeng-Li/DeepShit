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
  const { channels } = useChannels();
  const { messages, loading, sendMessage } = useMessages(channelId);

  const channel = channels.find((c) => c.id === channelId);

  return (
    <>
      <div className="flex-1 flex flex-col">
        <ChannelHeader
          name={channel?.name || "Loading..."}
          description={channel?.description}
        />
        <MessageList messages={messages} loading={loading} />
        <MessageInput onSend={sendMessage} />
      </div>
      <MemberList />
    </>
  );
}
