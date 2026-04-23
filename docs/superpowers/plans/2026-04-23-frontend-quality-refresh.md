# Frontend Quality Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将前端界面从简陋 demo 提升为更成熟、密度更高的 Discord 风格产品界面，同时保持现有数据流和三栏骨架不变。

**Architecture:** 继续沿用 Next.js App Router 与现有 hooks/API，先改造壳层组件，再改造聊天主区组件。通过小而清晰的展示组件、统一的深色视觉变量和更丰富的状态元素提升产品感，不引入新的状态管理或重路由。

**Tech Stack:** Next.js 16 App Router、React 19、Tailwind CSS 4、Base UI、lucide-react、framer-motion

---

## File Structure

- `frontend/src/app/layout.tsx`：全局壳层背景、主区域约束
- `frontend/src/app/page.tsx`：首页空状态与引导
- `frontend/src/app/globals.css`：深色主题变量、滚动条、背景层次
- `frontend/src/app/channels/[channelId]/page.tsx`：频道页布局组装与频道上下文透传
- `frontend/src/components/layout/sidebar.tsx`：品牌区、频道分组、频道项状态
- `frontend/src/components/layout/channel-header.tsx`：频道头信息条、标签、统计
- `frontend/src/components/layout/member-list.tsx`：成员分组、状态、角色标签
- `frontend/src/components/chat/message-list.tsx`：消息时间线、空态、加载态
- `frontend/src/components/chat/message-item.tsx`：消息单元、发送者标签、内容附件
- `frontend/src/components/chat/message-input.tsx`：增强输入容器和操作位
- `frontend/src/components/chat/paper-card.tsx`：论文主题卡片
- `frontend/src/types/index.ts`：如有必要，补充仅用于展示的类型约束

### Task 1: Refresh the global shell

**Files:**
- Modify: `frontend/src/app/layout.tsx`
- Modify: `frontend/src/app/page.tsx`
- Modify: `frontend/src/app/globals.css`

- [ ] **Step 1: Write the failing visual target**

明确首页与全局壳层需满足：
- 深色背景有层次，不再是单一纯色平铺
- 首页空状态包含品牌、说明、引导信息
- 主区域具备产品化容器边界

- [ ] **Step 2: Run current lint baseline**

Run: `npm run lint`
Expected: PASS，作为 UI 改造前基线

- [ ] **Step 3: Implement shell refresh**

实现：
- 给 `layout.tsx` 增加整体背景层、内容约束类名
- 给 `page.tsx` 增加成熟的空状态面板和引导文案
- 给 `globals.css` 增加深色主题细节、滚动条与背景渐变

- [ ] **Step 4: Verify shell compiles**

Run: `npm run build`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/app/layout.tsx frontend/src/app/page.tsx frontend/src/app/globals.css
git commit -m "feat: refresh frontend shell"
```

### Task 2: Upgrade navigation and channel context

**Files:**
- Modify: `frontend/src/app/channels/[channelId]/page.tsx`
- Modify: `frontend/src/components/layout/sidebar.tsx`
- Modify: `frontend/src/components/layout/channel-header.tsx`

- [ ] **Step 1: Define navigation grouping and header states**

明确：
- 频道按语义分组显示
- 当前频道高亮、热度点、状态文案齐备
- header 显示频道描述、标签、讨论状态

- [ ] **Step 2: Run lint for touched files**

Run: `npm run lint -- frontend/src/app/channels/[channelId]/page.tsx frontend/src/components/layout/sidebar.tsx frontend/src/components/layout/channel-header.tsx`
Expected: PASS 或只出现与改动直接相关的问题

- [ ] **Step 3: Implement navigation and header refresh**

实现：
- `sidebar.tsx` 添加品牌区、分组标题、频道元信息、占位操作
- `channel-header.tsx` 添加 badge、频道描述、在线/讨论统计
- `page.tsx` 透传频道数据给 header，保持现有数据流不变

- [ ] **Step 4: Re-run lint**

Run: `npm run lint`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/app/channels/[channelId]/page.tsx frontend/src/components/layout/sidebar.tsx frontend/src/components/layout/channel-header.tsx
git commit -m "feat: upgrade channel shell components"
```

### Task 3: Enrich the member rail

**Files:**
- Modify: `frontend/src/components/layout/member-list.tsx`

- [ ] **Step 1: Define member presentation states**

明确：
- 活跃成员与普通成员分组
- 在线/离线状态清晰
- 角色标签与侧栏摘要信息增强

- [ ] **Step 2: Run lint for member list**

Run: `npm run lint -- frontend/src/components/layout/member-list.tsx`
Expected: PASS 或仅暴露本文件问题

- [ ] **Step 3: Implement member rail refresh**

实现：
- 顶部摘要区
- 成员分组标题与统计
- 成员条目中的状态点、标签、辅助描述

- [ ] **Step 4: Re-run lint**

Run: `npm run lint`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/layout/member-list.tsx
git commit -m "feat: enrich member rail"
```

### Task 4: Refresh message timeline and cards

**Files:**
- Modify: `frontend/src/components/chat/message-list.tsx`
- Modify: `frontend/src/components/chat/message-item.tsx`
- Modify: `frontend/src/components/chat/paper-card.tsx`
- Modify: `frontend/src/types/index.ts` (only if typing support is needed)

- [ ] **Step 1: Define message hierarchy targets**

明确：
- 消息区要有更强的时间线节奏
- 消息头信息、正文、附件卡片层级明确
- 论文卡是聊天流视觉重心而不是普通附件

- [ ] **Step 2: Run lint on chat presentation files**

Run: `npm run lint -- frontend/src/components/chat/message-list.tsx frontend/src/components/chat/message-item.tsx frontend/src/components/chat/paper-card.tsx`
Expected: PASS 或仅出现改动相关问题

- [ ] **Step 3: Implement timeline refresh**

实现：
- `message-list.tsx` 增加加载态、空态、时间分隔样式
- `message-item.tsx` 增加 badge、消息容器层次、附件渲染
- `paper-card.tsx` 增加标题、来源、标签、摘要和 CTA 的讨论卡样式

- [ ] **Step 4: Re-run lint/build**

Run: `npm run lint && npm run build`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/chat/message-list.tsx frontend/src/components/chat/message-item.tsx frontend/src/components/chat/paper-card.tsx frontend/src/types/index.ts
git commit -m "feat: refresh chat timeline and paper cards"
```

### Task 5: Refresh composer and final verification

**Files:**
- Modify: `frontend/src/components/chat/message-input.tsx`
- Verify: `frontend/package.json`

- [ ] **Step 1: Define composer targets**

明确：
- 输入区更厚实，有动作按钮位
- placeholder 更符合讨论语境
- 与消息流底部视觉闭环完整

- [ ] **Step 2: Run lint for composer**

Run: `npm run lint -- frontend/src/components/chat/message-input.tsx`
Expected: PASS 或仅出现本文件问题

- [ ] **Step 3: Implement composer refresh**

实现：
- 外层面板容器
- 左右两侧轻量操作按钮
- 更强的输入框视觉层级和文案

- [ ] **Step 4: Final verification**

Run:
- `npm run lint`
- `npm run build`

Expected:
- 所有前端校验通过
- 页面可在本地 dev 环境正常展示

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/chat/message-input.tsx
git commit -m "feat: polish chat composer"
```
