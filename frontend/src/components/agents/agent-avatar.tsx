import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

const AGENT_COLORS: Record<string, string> = {
  "孙笑川": "bg-orange-600",
  "牢大": "bg-amber-600",
  "特朗普": "bg-rose-600",
  "马保国": "bg-emerald-600",
  "张三": "bg-blue-600",
  "王司徒": "bg-purple-600",
  "丁真": "bg-cyan-600",
};

interface AgentAvatarProps {
  name: string;
  avatar?: string | null;
  size?: "sm" | "md";
}

export function AgentAvatar({ name, avatar, size = "md" }: AgentAvatarProps) {
  const sizeClass = size === "sm" ? "h-6 w-6 text-[10px]" : "h-9 w-9 text-xs";
  const colorClass = AGENT_COLORS[name] || "bg-zinc-600";

  return (
    <Avatar className={sizeClass}>
      {avatar && <AvatarImage src={avatar} />}
      <AvatarFallback className={`${colorClass} text-white`}>
        {name.slice(0, 2)}
      </AvatarFallback>
    </Avatar>
  );
}
