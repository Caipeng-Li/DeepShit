# DeepShit Idea Factory Design

## Positioning

DeepShit is no longer framed as another paper-reading tool. The demo output is a **Bad Research Idea Factory**: given a real paper seed, agents privately understand the paper, publicly roast and derail it, then synthesize a cursed but paper-shaped proposal.

## User-Visible Flow

1. User clicks generate directly, or optionally enters an arXiv URL, arXiv ID, or research keywords.
2. The system shows a short multi-agent roast room transcript.
3. The system generates a final **DeepShit Proposal**.
4. The proposal includes a **DeepShit Score** with Chinese entertainment metrics.

## Private Flow

The system first creates a private honest briefing:

- What the paper does
- Core method
- Main claim
- Suspicious points
- Derailment hooks

This briefing is passed into later prompts but is not exposed in the API response or UI. The point is to keep the output grounded without making the product look like a generic paper summarizer.

## Fuel Pack

V1 uses a curated, non-network fuel pack:

- Academic memes
- Big-tech PUA language
- Lab-life jokes
- Absurd daily-life domains

This keeps the hackathon demo fast and stable. V1 resolves papers through arXiv lookup rather than generic web search. Empty input uses the same default research directions as the daily paper flow: LLM, multi-agent, self-evolution, and deep research.

## Final Artifact

The final artifact is a fixed-format **DeepShit Proposal**:

- Title
- One-line Pitch
- Seed Paper
- Abstract
- Core Idea
- Method
- Fake Experiments
- Why Reviewers Might Buy It
- Why It Is DeepShit
- Reviewer #2 Comment
- DeepShit Score

## DeepShit Score

The score is intentionally lightweight and fun. It uses six public-facing Chinese metrics:

- 离谱度
- 论文味
- 跑偏丝滑度
- 审稿人破防值
- 组会存活率
- 大厂落地幻觉

The score should feel entertaining rather than rigorous. It should reward ideas that are absurd, paper-shaped, and visibly derived from the seed paper.

## Content Boundary

DeepShit should roast methods, claims, hype, benchmarks, evaluation setups, and application framing. It should not attack authors personally, invent private gossip, or rely on defamatory claims.
