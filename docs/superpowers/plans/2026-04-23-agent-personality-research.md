# Agent Personality Research Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将智能体配置、人设和 Scholar Tea 的作者团队检索上下文接入现有回复链路。

**Architecture:** 保留现有 AgentManager/ReplyEngine 调度结构，只在 seed 配置覆盖、agent research context 和 prompt 注入处做最小扩展。检索服务独立为小模块，测试中用 fake searcher，避免真实网络依赖。

**Tech Stack:** Python 3.10、FastAPI backend、SQLAlchemy async、httpx、pytest、pytest-asyncio

---

### Task 1: Add tests for config override and rename

**Files:**
- Modify: `backend/tests/test_seed_config.py`
- Modify: `backend/scripts/seed.py`

- [ ] **Step 1: Write failing tests**

Add tests proving `apply_config` can override personality fields and rename existing `Gossip Girl` to `Scholar Tea`.

- [ ] **Step 2: Verify tests fail**

Run: `cd backend && python -m pytest tests/test_seed_config.py -q`
Expected: FAIL because override/rename helpers do not exist yet.

- [ ] **Step 3: Implement minimal seed support**

Update `backend/scripts/seed.py` with allowed override fields and rename alias support.

- [ ] **Step 4: Verify tests pass**

Run: `cd backend && python -m pytest tests/test_seed_config.py -q`
Expected: PASS

### Task 2: Add research context service

**Files:**
- Create: `backend/app/agents/research.py`
- Create: `backend/tests/test_agent_research.py`

- [ ] **Step 1: Write failing tests**

Test title extraction, no-result fallback text, and fake client academic result formatting.

- [ ] **Step 2: Verify tests fail**

Run: `cd backend && python -m pytest tests/test_agent_research.py -q`
Expected: FAIL because service does not exist.

- [ ] **Step 3: Implement research module**

Create `AgentResearcher` with academic lookup via injectable async client and safe fallback.

- [ ] **Step 4: Verify tests pass**

Run: `cd backend && python -m pytest tests/test_agent_research.py -q`
Expected: PASS

### Task 3: Inject research context into Scholar Tea replies

**Files:**
- Modify: `backend/app/agents/agent.py`
- Modify: `backend/app/agents/reply_engine.py`
- Modify: `backend/tests/test_agents.py`

- [ ] **Step 1: Write failing tests**

Test `Scholar Tea` receives research context and prompt includes no-fabrication instructions.

- [ ] **Step 2: Verify tests fail**

Run: `cd backend && python -m pytest tests/test_agents.py -q`
Expected: FAIL because research context is not wired.

- [ ] **Step 3: Wire context into reply engine**

Pass `research_context` only for `Scholar Tea`, with safe fallback for other agents.

- [ ] **Step 4: Verify tests pass**

Run: `cd backend && python -m pytest tests/test_agents.py -q`
Expected: PASS

### Task 4: Update personalities and UI role mapping

**Files:**
- Modify: `backend/scripts/seed.py`
- Modify: `agents.yaml`
- Modify: `frontend/src/components/layout/member-list.tsx`

- [ ] **Step 1: Update defaults**

Refresh default personalities and rename `Gossip Girl` to `Scholar Tea`.

- [ ] **Step 2: Update config override keys**

Change `agents.yaml` from `Gossip Girl` to `Scholar Tea`.

- [ ] **Step 3: Update frontend role label**

Map `Scholar Tea` to a role like `Intel`.

- [ ] **Step 4: Run targeted validation**

Run:
- `cd backend && python -m pytest tests/test_seed_config.py tests/test_agent_research.py tests/test_agents.py -q`
- `cd frontend && npm run lint`

Expected: PASS

### Task 5: Full verification and commit

**Files:**
- Verify backend and frontend changes.

- [ ] **Step 1: Run full backend tests**

Run: `cd backend && python -m pytest -q`
Expected: PASS

- [ ] **Step 2: Run frontend build**

Run: `cd frontend && npm run build`
Expected: PASS

- [ ] **Step 3: Commit**

Run:
```bash
git add agents.yaml backend/app/agents backend/scripts/seed.py backend/tests frontend/src/components/layout/member-list.tsx docs/superpowers/specs/2026-04-23-agent-personality-research-design.md docs/superpowers/plans/2026-04-23-agent-personality-research.md
git commit -m "feat: add research-backed agent personalities"
```
