import type { ContentItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { ArrowUpRight, BookOpen, FileText } from "lucide-react";

interface PaperCardProps {
  paper: Pick<ContentItem, "title" | "summary" | "url" | "authors" | "tags" | "source">;
}

export function PaperCard({ paper }: PaperCardProps) {
  return (
    <div className="mt-4 max-w-2xl rounded-3xl border border-white/8 bg-zinc-950/80 p-4 shadow-[0_12px_40px_rgba(0,0,0,0.18)]">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.18em] text-zinc-500">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-400/12 text-indigo-100 ring-1 ring-indigo-300/20">
            <BookOpen className="size-4" />
          </div>
          <span>{paper.source || "paper"}</span>
        </div>
        <Badge className="rounded-full bg-amber-400/15 px-2 py-0 text-[10px] text-amber-100">
          Discussion Pick
        </Badge>
      </div>

      <div className="mt-4 text-base font-semibold leading-7 text-white">{paper.title}</div>

      {paper.authors && (
        <div className="mt-2 text-xs text-zinc-500">
          {paper.authors.slice(0, 3).join(", ")}
          {paper.authors.length > 3 && ` +${paper.authors.length - 3}`}
        </div>
      )}

      {!!paper.tags?.length && (
        <div className="mt-3 flex flex-wrap gap-2">
          {paper.tags.slice(0, 3).map((tag) => (
            <Badge
              key={tag}
              variant="outline"
              className="rounded-full border-white/10 bg-white/[0.03] px-2 py-0 text-[10px] text-zinc-400"
            >
              <FileText className="mr-1 size-3" />
              {tag}
            </Badge>
          ))}
        </div>
      )}

      {paper.summary && (
        <div className="mt-4 line-clamp-4 text-sm leading-6 text-zinc-400">{paper.summary}</div>
      )}

      {paper.url && (
        <a
          href={paper.url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-4 inline-flex items-center gap-2 text-sm text-indigo-300 transition hover:text-indigo-200"
        >
          View paper
          <ArrowUpRight className="size-4" />
        </a>
      )}
    </div>
  );
}
