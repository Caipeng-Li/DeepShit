# DeepShit Agent Prompt Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make DeepShit agents feel like a meme-heavy paper group chat that turns real paper details into half-serious, half-unhinged proposal ideas.

**Architecture:** Keep the existing FastAPI, SQLAlchemy, EventBus, and LiteLLM flow. Change the seeded agent roster, simplify the shared reply prompt, add recent channel context before each agent reply, and remove final proposal flavor rewriting. Keep the public API shape and message JSON shape stable.

**Tech Stack:** Python 3.10+, FastAPI, SQLAlchemy asyncio, Pydantic v2, pytest, LiteLLM, Next.js/TypeScript for frontend labels.

---

## File Structure

- `backend/scripts/seed.py`: source of default agent roster and rename aliases.
- `backend/app/agents/reply_engine.py`: shared runtime prompt and lightweight reply cleanup.
- `backend/app/agents/manager.py`: agent scheduling and context assembly before LLM calls.
- `backend/app/idea_factory/runner.py`: final proposal synthesis prompt and post-processing.
- `backend/tests/test_seed_config.py`: roster and alias tests.
- `backend/tests/test_agents.py`: reply prompt and context behavior tests.
- `backend/tests/test_idea_factory.py`: final proposal prompt and sanitization tests.
- `frontend/src/components/agents/agent-avatar.tsx`: role color/name map.
- `frontend/src/components/layout/member-list.tsx`: public role labels in right rail.

## Task 1: Update Tests for the New Roster

**Files:**
- Modify: `backend/tests/test_seed_config.py`
- Modify: `backend/tests/test_agents.py`

- [ ] **Step 1: Update seed roster expectations**

Expected default names:

```python
{
    "孙笑川",
    "牢大",
    "特朗普",
    "马保国",
    "张三",
    "王司徒",
    "丁真",
}
```

Keep rename aliases for legacy rows so old database agents are reused where possible.

- [ ] **Step 2: Update personality tests**

Assert that:

- `牢大` includes `what can I say` and `mamba out`.
- `丁真` includes `芝士雪豹` and `电子烟`.
- Prompt tests do not require old names such as `Method Police`, `Tieba 哥`, `Dr. KPI`, or `Newbie PM`.
- Tests reject explicit flavor-word allowlists/banlists, not natural flavor.

- [ ] **Step 3: Run focused tests and confirm expected failures before implementation**

Run:

```bash
cd backend && python -m pytest tests/test_seed_config.py tests/test_agents.py -q
```

Expected: FAIL until implementation is updated.

## Task 2: Implement the New Seeded Agents

**Files:**
- Modify: `backend/scripts/seed.py`
- Modify: `agents.yaml`
- Modify: `frontend/src/components/agents/agent-avatar.tsx`
- Modify: `frontend/src/components/layout/member-list.tsx`

- [ ] **Step 1: Replace `DEFAULT_AGENTS`**

Use seven agents:

- `孙笑川`
- `牢大`
- `特朗普`
- `马保国`
- `张三`
- `王司徒`
- `丁真`

Each agent should have concise `personality` and `speaking_style` fields. Avoid long negative lists. Make catchphrases optional and explicitly non-repetitive.

- [ ] **Step 2: Update `AGENT_RENAME_ALIASES`**

Map old rows to new names conservatively:

```python
{
    "孙笑川": ["Tieba 哥"],
    "牢大": [],
    "特朗普": ["Grant Whisperer"],
    "马保国": ["Citation Alchemist"],
    "张三": ["Method Police"],
    "王司徒": ["冷面审稿人", "Reviewer No.2", "Devil's Advocate"],
    "丁真": ["Newbie PM", "Newbie"],
}
```

- [ ] **Step 3: Update config and frontend role labels**

Change `agents.yaml` agent override keys to the new names. Update avatar color map and member role labels to avoid stale labels.

- [ ] **Step 4: Run roster tests**

Run:

```bash
cd backend && python -m pytest tests/test_seed_config.py -q
```

Expected: PASS.

## Task 3: Simplify the Runtime Reply Prompt

**Files:**
- Modify: `backend/app/agents/reply_engine.py`
- Modify: `backend/tests/test_agents.py`

- [ ] **Step 1: Replace the long negative prompt**

Use a shorter prompt with these sections:

- identity
- recent conversation
- task
- boundaries
- JSON output shape

The prompt should direct agents to react to the last speaker and push the idea one step weirder or more paper-shaped.

- [ ] **Step 2: Keep only minimal cleanup**

Keep `_sanitize_agent_reply_content` for handoff-prefix cleanup if still useful. Do not add flavor-word bans or replacements.

- [ ] **Step 3: Run prompt tests**

Run:

```bash
cd backend && python -m pytest tests/test_agents.py -q
```

Expected: PASS.

## Task 4: Add Recent Channel Context to Agent Replies

**Files:**
- Modify: `backend/app/agents/manager.py`
- Modify: `backend/tests/test_agents.py`

- [ ] **Step 1: Add a context helper**

Add a helper in `AgentManager` that loads the last 12 non-empty messages for a channel from `Message`, ordered oldest-to-newest, formatted as:

```text
Sender: content
```

Skip messages beginning with `<!-- deepshit-proposal -->`.

- [ ] **Step 2: Use helper before each agent reply**

In `_channel_processor`, replace single-event `context_messages` with the loaded recent context when calling `_agent_reply`.

- [ ] **Step 3: Add tests**

Test that helper formats recent messages and excludes final proposal artifacts. Keep tests using fake session/mocking where possible.

- [ ] **Step 4: Run agent tests**

Run:

```bash
cd backend && python -m pytest tests/test_agents.py tests/test_realtime_forwarding.py -q
```

Expected: PASS.

## Task 5: Remove Final Proposal Flavor Rewriting

**Files:**
- Modify: `backend/app/idea_factory/runner.py`
- Modify: `backend/tests/test_idea_factory.py`

- [ ] **Step 1: Rewrite final synthesis prompt**

Remove the dominant "serious surface language" direction. Ask for a paper-shaped artifact with visible weirdness and high-level safety boundaries.

- [ ] **Step 2: Remove hard surface replacements**

Delete `_SURFACE_LANGUAGE_REPLACEMENTS`, `_enforce_serious_surface_language`, and related recursive sanitizers, unless another caller still needs them. Fallback documents should return directly.

- [ ] **Step 3: Update tests**

Remove tests that assert banned flavor fragments are absent. Add tests that final prompt does not include flavor-word allowlists/banlists or hard sanitization expectations.

- [ ] **Step 4: Run idea factory tests**

Run:

```bash
cd backend && python -m pytest tests/test_idea_factory.py -q
```

Expected: PASS.

## Task 6: Verification

**Files:**
- No new files.

- [ ] **Step 1: Run focused backend suite**

Run:

```bash
cd backend && python -m pytest tests/test_seed_config.py tests/test_agents.py tests/test_idea_factory.py tests/test_api_chat.py -q
```

Expected: PASS.

- [ ] **Step 2: Run frontend lint/build if frontend files changed**

Run:

```bash
cd frontend && npm run lint
cd frontend && npm run build
```

Expected: PASS.

- [ ] **Step 3: Summarize changed files**

List only files changed for this prompt redesign, and explicitly mention any tests or builds that could not run.
