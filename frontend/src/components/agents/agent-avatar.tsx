import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

const AGENT_COLORS: Record<string, string> = {
  "孙笑川": "bg-orange-600",
  "牢大": "bg-amber-600",
  "特朗普": "bg-rose-600",
  "秦川": "bg-blue-600",
  "奶龙": "bg-emerald-600",
};

const AGENT_AVATARS: Record<string, string> = {
  "孙笑川": "/avatars/sunxiaochuan.png",
  "牢大": "/avatars/laoda.png",
  "特朗普": "/avatars/trump.png",
  "秦川": "/avatars/qinchuan.png",
  "奶龙": "/avatars/nailong.png",
};

interface AgentAvatarProps {
  name: string;
  avatar?: string | null;
  size?: "sm" | "md";
}

export function AgentAvatar({ name, avatar, size = "md" }: AgentAvatarProps) {
  const sizeClass = size === "sm" ? "h-6 w-6 text-[10px]" : "h-9 w-9 text-xs";
  const colorClass = AGENT_COLORS[name] || "bg-zinc-600";
  const src = avatar || AGENT_AVATARS[name];

  return (
    <Avatar className={`${sizeClass} overflow-hidden`}>
      {src && <AvatarImage src={src} className="object-cover" />}
      <AvatarFallback className={`${colorClass} text-white`}>
        {name.slice(0, 2)}
      </AvatarFallback>
    </Avatar>
  );
}
