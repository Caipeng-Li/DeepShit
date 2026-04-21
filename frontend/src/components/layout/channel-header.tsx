interface ChannelHeaderProps {
  name: string;
  description?: string | null;
}

export function ChannelHeader({ name, description }: ChannelHeaderProps) {
  return (
    <div className="h-12 border-b border-zinc-800 flex items-center px-4 bg-zinc-900">
      <span className="font-semibold text-white"># {name}</span>
      {description && (
        <>
          <span className="mx-2 text-zinc-700">|</span>
          <span className="text-sm text-zinc-500 truncate">{description}</span>
        </>
      )}
    </div>
  );
}
