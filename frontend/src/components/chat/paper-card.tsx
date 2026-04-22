import type { ContentItem } from "@/types";

interface PaperCardProps {
  paper: ContentItem;
}

export function PaperCard({ paper }: PaperCardProps) {
  return (
    <div className="border border-zinc-700 rounded-lg p-3 my-2 bg-zinc-800/50 max-w-lg">
      <div className="text-sm font-semibold text-white mb-1">{paper.title}</div>
      {paper.authors && (
        <div className="text-xs text-zinc-500 mb-2">
          {paper.authors.slice(0, 3).join(", ")}
          {paper.authors.length > 3 && ` +${paper.authors.length - 3}`}
        </div>
      )}
      {paper.summary && (
        <div className="text-xs text-zinc-400 line-clamp-3">{paper.summary}</div>
      )}
      {paper.url && (
        <a
          href={paper.url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-indigo-400 hover:underline mt-2 inline-block"
        >
          View on arXiv
        </a>
      )}
    </div>
  );
}
