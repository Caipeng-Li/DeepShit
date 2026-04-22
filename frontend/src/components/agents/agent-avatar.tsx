import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

const AGENT_COLORS: Record<string, string> = {
  "Prof. Stern": "bg-blue-600",
  "Dr. Push": "bg-red-600",
  Wiki: "bg-green-600",
  "Tieba 哥": "bg-orange-600",
  "Gossip Girl": "bg-pink-600",
  "Devil's Advocate": "bg-purple-600",
  Newbie: "bg-cyan-600",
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
