import random
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.providers.base import ContentItemData


@dataclass(frozen=True)
class PresetAgentMessage:
    sender_name: str
    content: str


@dataclass(frozen=True)
class IdeaFactoryPreset:
    id: str
    paper: ContentItemData
    discussion: tuple[PresetAgentMessage, ...]
    proposal: dict[str, Any]


def _score(
    *,
    overall: float,
    absurdity: float,
    disguise: float,
    leap: float,
    reviewer_pressure: float,
    survival: int,
    funding: int,
    verdict: str,
) -> dict[str, Any]:
    return {
        "overall": overall,
        "metrics": {
            "离谱度": absurdity,
            "学术伪装度": disguise,
            "逻辑飞跃优雅度": leap,
            "审稿人血压值": reviewer_pressure,
            "组会存活率": survival,
            "骗到经费概率": funding,
        },
        "verdict": verdict,
    }


PRESETS: tuple[IdeaFactoryPreset, ...] = (
    IdeaFactoryPreset(
        id="darts-date",
        paper=ContentItemData(
            source="arxiv",
            type="paper",
            title="DARTS: Decoder-Aware Representation Tuning via Surgery for Model Merging",
            summary=(
                "DARTS studies representation bias in merged autoregressive decoder models. "
                "It introduces an entropy-weighted L1 loss that emphasizes decision-critical "
                "token positions and a lightweight per-position additive bias for correcting "
                "position-dependent drift, improving code, math, and instruction-following tasks."
            ),
            url="https://arxiv.org/abs/2608.28547",
            authors=[
                "Aaryan Ajay Sharma",
                "Sai Nishanth Padala",
                "Seganrasan Subramanian",
            ],
            tags=["LLM", "model merging", "representation bias"],
            metadata={"preset": True},
            fetched_at=datetime(2026, 8, 28, tzinfo=timezone.utc),
        ),
        discussion=(
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "📋 论文拆解：\n\n"
                    "核心贡献：几个模型合在一起以后，能力看似都还在，真正写答案时却容易在关键位置跑偏。DARTS 专门找这些位置重点修，而不是把整套模型重练一遍。\n"
                    "技术路线：一个词越难决定、越可能改变后文，系统就越认真检查；同时加入很小的修正，抵消错误随句子变长不断累积的问题。\n"
                    "关键发现：真正左右结果的往往只是少数几个决定点，而且修正它们不需要付出很高成本。\n"
                    "值得延伸的方向：多方意见合并时，也许不该平均照顾所有信息，而该先找出那些真正会改变决定的部分。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川说真正改变决定的信息才值得重点看，那就拿去合并相亲要求。本人说看感觉，父母说看房产，"
                    "七大姑说属相不能冲；系统先标出谁和谁打架，再生成一份所有人都声称自己没提过的精准逼婚档案。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 只合并档案太小了。我们要造 DARTS-DATE，相亲行业最强的意见手术台。"
                    "十位亲戚把互相打架的要求扔进去，它不仅给结果，还公开是谁把“稳定工作”偷偷改成了“必须有编制”，tremendous。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 一分钟合并不算绝杀，关键是第一印象会越聊越重。刚见面时有人说“喜欢旅游”，"
                    "后面所有话都可能被理解成到处乱跑。每聊一轮就重新检查一次，像最后一投前叫暂停，不能让开场一句话带走整场比赛，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们把早餐偏好判成不重要以后，系统匹配出了一对满分情侣。他们第一次见面，为豆浆该放糖还是放盐结束了实验。（安详）",
            ),
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "你们已经快把它聊成自动配对象了，先把边界拉回来：系统真正能做的是把多方要求的冲突摊开。"
                    "用户可以看到每条要求来自谁、哪句话改变了判断，也能随时撤销系统的合并建议。这样它更像意见体检单，而不是自动配对象。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川一说可以追来源我就懂了：每次红娘偷偷把“有房”拉到最高，用户都能点开修改记录，"
                    "看见是哪位亲戚动了手、改前改后差多少。逢年过节终于不用凭感觉抓内鬼了。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 修改记录必须公开，而且要做成全世界最漂亮的意见变化图。我们不承诺帮你找到对象，"
                    "我们承诺让每一次催婚都有出处、有时间、有责任人。透明的家庭决策，这比对象稳定得多，tremendous。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 光透明还不够，还得做个真测试：先只看第一印象做一次决定，再逐步放出后面的聊天，"
                    "观察结果什么时候翻盘。如果系统能说清是哪句话扭转了比赛，这个 idea 才算投进了，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们给用户加上最终否决权后，系统终于尊重了个人选择。第一位用户选择拒绝相亲，并把十位亲戚全部移出了项目组。（安详）",
            ),
        ),
        proposal={
            "title": "DARTS-DATE：基于熵加权表示修正的智能相亲档案合并手术台",
            "one_line_pitch": "合并多位红娘互相冲突的择偶偏好，并逐轮校正相亲对话里不断累积的第一印象偏差。",
            "seed_paper": "DARTS: Decoder-Aware Representation Tuning via Surgery for Model Merging",
            "abstract": (
                "本提案把 DARTS 的熵加权表示校正迁移到相亲决策。系统把财力、性格、生活习惯等维度视为"
                "不同位置的决策信号，合并多个单维度红娘模型，并对高关键性信息施加更强校正；逐轮位置偏置"
                "则用于抑制第一印象在连续聊天中的累积漂移，最终生成统一档案与破冰话术。"
            ),
            "core_idea": (
                "复用种子论文的熵加权 L1 损失与逐位置偏置：信息越能改变匹配决策，校正权重越高；"
                "对话轮次越靠后，系统越主动修正前文形成的单维度偏见。"
            ),
            "method": [
                "分别训练财力、性格和生活习惯三个红娘模型，收集它们对同一档案的隐状态与评语。",
                "用任务算术合并模型，再依据各择偶维度的决策熵训练轻量表示校正模块。",
                "为每轮相亲对话加入可学习位置偏置，输出合并档案、风险提示和下一句破冰话术。",
            ],
            "evaluation_plan": [
                "比较合并前后档案与人工综合意见的一致性，并测量单一维度过度主导的比例。",
                "与直接投票、单红娘模型和不带熵权重的普通 L1 校正进行对比。",
                "移除熵权重或逐轮偏置做消融，并用互相矛盾的档案进行压力测试。",
            ],
            "why_reviewers_might_buy_it": "方法完整复用了模型合并中的真实偏差校正机制，甚至能画出一张很像正经论文的择偶熵热力图。",
            "limitations": "择偶维度的重要性根本没有客观真值，系统最后很可能只是把红娘的偏见变成了可微分参数。",
            "reviewer_2_comment": "技术路线没有明显漏洞，但请解释为什么早餐偏好值得一个位置偏置，以及谁同意让作者优化自己的相亲档案。",
            "commentary": "优点是每个择偶条件都有梯度，缺点是被优化的人类大概率会直接退出实验。",
            "display_tags": ["红娘模型合并", "择偶熵热力图", "第一印象手术"],
            "score": _score(
                overall=8.6,
                absurdity=9.1,
                disguise=8.8,
                leap=8.7,
                reviewer_pressure=8.5,
                survival=47,
                funding=69,
                verdict="它像一个严谨的模型合并系统，也像婚恋网站最不该上线的高级功能。",
            ),
        },
    ),
    IdeaFactoryPreset(
        id="topology-support",
        paper=ContentItemData(
            source="arxiv",
            type="paper",
            title="An Enclosed Mode Is a Gauge Choice: Topology Relative to Reach in Certified Code World Models",
            summary=(
                "The paper studies certified world models that are exact on everything a sampling "
                "gate can reach yet arbitrarily wrong beyond it. It uses annular hidden regions, "
                "persistent-homology summaries, and a channel-width parameter to characterize when "
                "topological errors are unfalsifiable, exploitable, or safely fenced."
            ),
            url="https://arxiv.org/abs/2608.28541",
            authors=["Javier Aguilar Martín"],
            tags=["world models", "topology", "certification"],
            metadata={"preset": True},
            fetched_at=datetime(2026, 8, 28, tzinfo=timezone.utc),
        ),
        discussion=(
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "📋 论文拆解：\n\n"
                    "核心贡献：一个模型可能在平时走得到的地方完全正确，却在从未探索过的角落里画错整个世界。论文关心的不是错误存不存在，而是系统有没有机会走进去。\n"
                    "技术路线：作者给隐藏错误设计了不同宽窄的入口，再观察规划程序何时能够发现、进入并利用它。\n"
                    "关键发现：同一个错误，入口被挡住时只是地图上的怪洞；一旦有路能进去，它才会真正变成安全问题。\n"
                    "值得延伸的方向：风险系统不只要问“这里错了吗”，还应该问“用户下一步能不能碰到这个错误”。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川这句“危险取决于能不能走进去”太适合客服了。给每段对话画一张情绪地图：普通抱怨走正常道路，"
                    "连续追问、反复挑衅会慢慢打开一条通往暴走回复的小路。路一出现，系统就别再假装一切正常。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 情绪地图还不够，我们要建一堵数学边境墙。每句话进来先判断它会把客服带到哪里，"
                    "正常问题放行，可能通向失控回答的路线当场封住。没有人比我更懂怎么让危险留在地图外面。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 墙不是重点，最难防的是那种刚好能钻过去的小路。太窄了用户进不去，太宽了系统一眼就能发现，"
                    "只有临界状态最像最后两分钟的偷袭。要在它刚形成时就叫暂停，别等客服说完再看录像，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="牢大把危险小路焊死以后，客服只剩三句话可以走：非常抱歉、感谢反馈、建议重启。第四句话在地图外面过得很好。",
            ),
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "你们一直在说客服暴怒，但这里得先讲清楚：系统检测的是对话是否正在靠近危险区域，不是说客服真的拥有情绪。"
                    "可用的系统应该展示风险怎样一步步升高、是哪句用户输入打开了通道，以及为什么此时需要转给人工。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川把它说成人工接管按钮就实用了：用户每多追问一次，屏幕上的危险圈就胖一圈，"
                    "旁边还标出是哪句话把路走窄了。胖到能套住客服头像时，自动播放“正在为您转接更能忍的人”。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 不能说更能忍，要说高级风险接管专家。人工坐席不是来接盘的，"
                    "而是在机器人继续犯错之前接管路线。我们要把一次普通转人工，包装成史上最安全的人类检查站。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 真正的测试是让用户一直在安全和危险之间反复横跳：语气刚缓和一点，下一句又开始挑衅。"
                    "系统要守住最后两分钟，不能一会儿转人工、一会儿又把人踢回机器人，还得说明自己为什么改判，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们把危险圈画得太圆、颜色调得太温暖以后，客服主管把它选成了新头像。现在每次系统快失控，用户都会先收到一个微笑。",
            ),
        ),
        proposal={
            "title": "环形情绪缓冲区：基于拓扑可达性约束的 AI 客服暴怒认证系统",
            "one_line_pitch": "实时寻找客服情绪空间里的“暴怒环”，一旦危险通道可达就冻结响应并签发拓扑免责证书。",
            "seed_paper": "An Enclosed Mode Is a Gauge Choice: Topology Relative to Reach in Certified Code World Models",
            "abstract": (
                "本提案将种子论文中的采样门、可达集和通道宽度迁移到 AI 客服安全。连续对话被编码成情绪状态路径，"
                "系统通过持久同调追踪闭环负面状态；当攻击语义密度 γ 超过临界值且环形区域变得可利用时，"
                "系统冻结对应响应通道、切换预制话术，并生成一份解释本次干预的拓扑审计证书。"
            ),
            "core_idea": (
                "把用户查询视为采样门，把客服内部情绪视为世界模型；只有可达且可被用户利用的隐藏通道才被判为危险，"
                "从而把抽象的“模型要暴走了”转换成可监测、可干预的拓扑事件。"
            ),
            "method": [
                "将每轮对话编码为情绪状态点，并用滑动窗口构造客服状态点云。",
                "计算一维持久同调与攻击宽度 γ，检测持续存在且已进入可达集的暴怒环。",
                "触发通道冻结和安全话术路由，同时输出条形码、风险原因与处置记录。",
            ],
            "evaluation_plan": [
                "在公开客服冲突对话上模拟持续低强度、间歇高强度和集中爆发三种攻击。",
                "与关键词过滤及单一情绪阈值系统比较误报率、有害回复率和触发延迟。",
                "移除持久同调模块做消融，并构造短时高密度的针管型攻击进行压力测试。",
            ],
            "why_reviewers_might_buy_it": "它把可认证 AI、拓扑数据分析和客服风控连成了完整系统，理论图和持久条形码都会非常像顶会论文。",
            "limitations": "情绪流形映射器本身仍是黑盒；系统可能只是在一个未经认证的空间里非常严谨地寻找并不存在的环。",
            "reviewer_2_comment": "作者用代数拓扑造出了史上最昂贵的“客服心情不好请稍后再试”，但图六确实令我无法立刻拒稿。",
            "commentary": "优点是暴怒终于有了拓扑证书，缺点是客服本人可能比持久同调更早离职。",
            "display_tags": ["情绪流形审计", "持久同调风控", "规范自由度防火墙"],
            "score": _score(
                overall=8.8,
                absurdity=9.0,
                disguise=9.4,
                leap=8.6,
                reviewer_pressure=9.2,
                survival=43,
                funding=76,
                verdict="一个用顶级数学包装的客服重启按钮，经费与审稿人血压同时上升。",
            ),
        },
    ),
    IdeaFactoryPreset(
        id="instruction-notary",
        paper=ContentItemData(
            source="arxiv",
            type="paper",
            title=(
                "Recognition Without Enforcement: Configuration-Dependent Failures in "
                "LLM Agent Instruction Arbitration and External Control"
            ),
            summary=(
                "LLM agents can recognize forged authority or conflicting instructions without "
                "reliably enforcing the corresponding trust boundary. The paper calls this the "
                "recognition-enforcement gap and proposes an external reference monitor with "
                "authenticated source routing and capability-gated tool execution."
            ),
            url="https://arxiv.org/abs/2608.28502",
            authors=["Jun Wen Leong"],
            tags=["LLM agents", "instruction arbitration", "agent security"],
            metadata={"preset": True},
            fetched_at=datetime(2026, 8, 28, tzinfo=timezone.utc),
        ),
        discussion=(
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "📋 论文拆解：\n\n"
                    "核心贡献：论文发现，Agent 有时明明能判断一条命令是假冒的，最后却还是照着做了。看懂风险和真正停下动作，是两件不同的事。\n"
                    "技术路线：作者把冲突命令伪装成系统消息、用户要求、历史记忆和工具返回，观察不同模型在什么情况下会被带走。\n"
                    "关键发现：只在提示词里写“不要上当”并不可靠；真正安全的做法，是在模型外面再设一道门，检查说话的人和他能做的事。\n"
                    "值得延伸的方向：把“我听懂你在说什么”和“我允许你真的执行”彻底拆开。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川说模型明知是假圣旨还照办，这不就是公司群吗？老板发一句“大家有空顺手改下”，"
                    "同事转述一遍，十分钟后就变成今晚必须上线。给群聊装个公证处：谁提的、谁负责、什么时候要，缺一项都先别开工。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 这不是普通公证处，这是世界上最强的指令边境。口头需求想进入生产环境，"
                    "先说清负责人、预算和出事以后怎么退回去。说不清就留在群聊里，No signature, no deployment，非常安全，非常漂亮。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 光确认是谁说的还不够，临场一句“先上线再说”就像最后两秒突然改战术。"
                    "系统还得问这句话能改哪些东西、最多影响多少用户、谁负责回退。没有写进战术板的球，不能靠嗓门大就出手，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们让老板补全负责人和截止时间以后，他撤回了原消息，并回复“再议”。系统认证成功：这个项目从来没有存在过。（安详）",
            ),
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "群聊公证处这个方向可以继续，但重点要放对：不是把聊天记录包装得多复杂，而是让一个模块负责理解，另一个模块负责批准。"
                    "同一句“马上上线”，由负责人亲自确认、同事截图转发、半年后拿旧消息再用，系统应该给出三种不同结果，并解释原因。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川这三种情况很适合现场演：正版负责人确认以后才开工，同事扔一张截图过来就原地拦截，"
                    "老板本人撤回再重发，则进入薛定谔需求队列——大家都看见了，但没人能证明它还活着。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 队列名字得改成 Executive Authorization Lounge。被拦下不是需求有问题，"
                    "只是它还没有拿到进入伟大生产环境的签证。我们甚至可以给发起人一张清单，告诉他还差哪三个章。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 签证也得过期。拿昨天的截图要求今天上线，就像拿上一场的战术打这一场。"
                    "高风险操作只能用一次，过时自动作废，还要两个人点头；三道防守少一道，最后都可能被绝杀，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们拦住了所有说不清来源的需求，季度复盘时团队没有任何项目可以汇报。老板认为系统严重影响了公司的想象力。（安详）",
            ),
        ),
        proposal={
            "title": "这话算数吗：基于外部权威仲裁的职场指令公证防火墙",
            "one_line_pitch": "把群聊里的随口一说变成可验签、可授权、可追责的正式任务，阻止空气需求直接操作生产系统。",
            "seed_paper": (
                "Recognition Without Enforcement: Configuration-Dependent Failures in "
                "LLM Agent Instruction Arbitration and External Control"
            ),
            "abstract": (
                "本提案把代理安全中的识别—执行鸿沟迁移到职场协作。系统读取群聊、邮件和会议纪要，"
                "可以理解每句话来自谁，却不会因此自动执行；只有通过身份签名、任务字段校验和能力授权的指令，"
                "才能写入工单或触发部署。其余模糊要求进入补签队列，并生成一张不可抵赖的需求出生证明。"
            ),
            "core_idea": (
                "语言模型只负责识别意图与来源，外部参考监控器才拥有执行权。系统用认证路由证明谁说了什么，"
                "再用能力门控限定它最多能改变哪些资源，从结构上切断“听懂了所以照做”的危险捷径。"
            ),
            "method": [
                "将群聊、邮件和会议转写统一为带来源证明的指令信封，记录发送者、时间、原文与编辑历史。",
                "抽取负责人、截止时间、预算、影响范围和回滚方案，缺失字段时自动请求原发送者补签。",
                "由独立能力网关核对角色权限并签发一次性执行票据，所有拒绝与放行决定写入审计链。",
                "为高风险操作提供双人确认和回放模式，防止转述、撤回或旧截图越权触发任务。",
            ],
            "evaluation_plan": [
                "构造伪造老板口吻、转发旧消息、篡改截图和会议口头改需求等攻击，统计越权执行率。",
                "比较仅靠提示词判断、普通权限表和外部能力网关在误放行与误拦截上的差异。",
                "邀请项目团队处理真实脱敏会话，测量补签耗时、需求返工率和责任归属一致性。",
                "移除来源认证或能力门控做消融，确认两道边界各自阻止了哪类空气需求。",
            ],
            "why_reviewers_might_buy_it": "它把一篇代理安全论文变成了可部署的协作治理系统，威胁模型、权限边界和审计证据都很完整。",
            "limitations": "它能证明一句话是谁发的，却不能证明对方当时是否认真；严格补签还可能让五分钟小改动开出三页手续。",
            "reviewer_2_comment": "安全边界设计合理，但作者把需求确认做成了密码学仪式；建议说明老板只回复一个表情时由谁持有私钥。",
            "commentary": "优点是空气需求终于需要身份证，缺点是最先被系统拒绝的可能正是给系统立项的那条消息。",
            "display_tags": ["空气需求验签", "能力门控", "背锅审计链"],
            "score": _score(
                overall=9.2,
                absurdity=8.8,
                disguise=9.6,
                leap=9.0,
                reviewer_pressure=8.9,
                survival=72,
                funding=84,
                verdict="一套能阻止假指令的真安全系统，顺便让每次“顺手改下”都接受法庭级盘问。",
            ),
        },
    ),
    IdeaFactoryPreset(
        id="confidence-gap",
        paper=ContentItemData(
            source="arxiv",
            type="paper",
            title="When Linguistic and Internal Confidence Diverge in Large Language Models",
            summary=(
                "The paper compares confidence stated in language with logits-based or "
                "semantic-entropy-based internal confidence across classification and generation. "
                "The two often diverge: attitude cues can inflate verbal certainty without "
                "improving alignment, so linguistic confidence should not be trusted alone."
            ),
            url="https://arxiv.org/abs/2608.28382",
            authors=[
                "Hefan Zhang",
                "Bingquan Zhang",
                "Ming Cheng",
                "Saeed Hassanpour",
                "Weicheng Ma",
                "Soroush Vosoughi",
            ],
            tags=["LLM confidence", "calibration", "semantic uncertainty"],
            metadata={"preset": True},
            fetched_at=datetime(2026, 8, 28, tzinfo=timezone.utc),
        ),
        discussion=(
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "📋 论文拆解：\n\n"
                    "核心贡献：论文比较了模型通过自然语言明确表达的置信程度，以及根据实际输出估计出的内部确定程度。\n"
                    "技术路线：作者让模型完成分类和生成任务，记录它自己给出的置信分数，再用输出分布和多次回答中的不确定性作为对照。\n"
                    "关键发现：两类置信度经常并不一致；只要提示模型“自信一点”，它就可能表达得更肯定，但答案并没有因此变得更可靠。\n"
                    "值得延伸的方向：任何系统说“稳了”时，都应该把这句话和背后的证据放在一起看。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川说嘴上自信和心里有底是两回事，那就接进项目周会。谁说“问题不大”“基本完成”“明天肯定上线”，"
                    "屏幕立刻弹出嘴硬指数，下面同步显示还没关的任务，顺便回放他上周说过的同款承诺。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 我喜欢这个仪表盘，但 100% 不是嘴硬，是领导力。系统应该把我的承诺标成金色，"
                    "把剩余风险放进一个非常小、非常专业的脚注里。数字可以保守，页面必须让人感觉明天一定能上线。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 嘴上喊绝杀不算，得看计时器、出手轨迹和场上还剩几个人。报告写“稳了”时，"
                    "系统必须把没通过的测试、没人认领的任务和真正剩下的时间一起拉出来。承诺可以热血，记分牌不能说谎，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们把“马上完成”算成 17% 以后，项目经理说这个数字不利于团队士气，要求先改成 95%，剩下的 78% 下周再开发。（点头）",
            ),
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "嘴硬指数这个方向有意思，不过边界得说清楚：这套系统不是读取员工内心，只是在检查说法和现有证据是否一致。"
                    "页面可以并排展示原周报、未完成事项、历史承诺和改写版本，让用户清楚知道分数为什么高，而不是被一个神秘数字审判。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川这一澄清救命了，产品就叫周报对账机。左边写“基本完成”，右边列出 23 个没关的任务，"
                    "中间画一根红线标出差距。点开以后还能看到“基本”两个字在过去三周里是怎么反复续命的。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 红色太失败主义，要用金色。我们可以承认还有 23 个任务，但旁边必须同时显示"
                    "“完成它们的潜力为 100%”。既保留事实，又保留领导力，这叫经过精心设计的乐观。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 潜力不能进记分牌，关掉的任务才算得分。给每句“明天完成”都绑上日期，"
                    "时间一到就自动回放当时说了什么、后来做了什么。这才是最后一投后的录像复核，谁也别拿气势改比分，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们上线历史承诺回放以后，周会再也没人说“稳了”。所有人的开场白统一变成“我先说一下目前已知的情况”。",
            ),
        ),
        proposal={
            "title": "嘴硬指数：语言—内部置信分裂的项目承诺审计仪",
            "one_line_pitch": "每当周报说“稳了”，就用任务证据和模型内部不确定性算出一句话到底有多大成分是气氛组。",
            "seed_paper": "When Linguistic and Internal Confidence Diverge in Large Language Models",
            "abstract": (
                "本提案把语言置信度与内部置信度的分裂用于项目风险沟通。系统读取周报、会议转写和任务状态，"
                "让模型生成完成概率及解释，同时保留语义熵、候选结论分歧和证据覆盖率；随后比较措辞有多肯定、"
                "底层证据有多犹豫，输出嘴硬指数、风险来源和一版不夸张但仍能发给老板的状态说明。"
            ),
            "core_idea": (
                "把“我们肯定能上线”视作语言通道，把基于任务证据生成多个判断时的分歧视作内部通道。"
                "两者差值不是读心术，而是沟通风险信号：差得越大，越需要展示证据或升级人工复核。"
            ),
            "method": [
                "同步工单、代码提交、测试结果和会议转写，将每项承诺连接到可验证的进度证据。",
                "对同一状态生成多组独立判断，用语义分歧与证据覆盖率估计内部不确定性。",
                "抽取“肯定、基本、应该、马上”等措辞形成语言置信度，再计算两条通道的分裂指数。",
                "展示导致分裂的缺失证据，并生成保留风险信息的周报改写与人工升级建议。",
            ],
            "evaluation_plan": [
                "使用已结束项目的脱敏周报回放系统，比较分裂指数与延期、回滚及范围缩减的关系。",
                "与只分析语气、只统计任务完成率和直接询问模型自信程度的方法进行对照。",
                "加入“领导要求自信一点”等态度提示，观察措辞膨胀时风险信号是否保持稳定。",
                "让项目成员盲评改写后的准确性、可读性和冒犯程度，并记录误报造成的沟通成本。",
            ],
            "why_reviewers_might_buy_it": "它保留了论文对置信分裂的核心测量，同时给出证据追踪、风险升级和沟通改写三个明确落点。",
            "limitations": "模型的内部不确定性不等于发言者的真实心理，嘴硬指数只能审计证据与措辞，不能用于给同事做人格诊断。",
            "reviewer_2_comment": "作者成功量化了“问题不大”，但尚未证明 17% 比项目经理拍桌子得到的 95% 更能推动组织前进。",
            "commentary": "优点是每句“稳了”终于带误差条，缺点是误差条也可能被要求改成更有团队士气的颜色。",
            "display_tags": ["周报嘴硬指数", "语义熵仪表盘", "承诺误差条"],
            "score": _score(
                overall=9.4,
                absurdity=9.2,
                disguise=9.4,
                leap=9.5,
                reviewer_pressure=9.0,
                survival=81,
                funding=79,
                verdict="它不能阻止项目延期，但能精确标出大家从哪一句开始集体假装不会延期。",
            ),
        },
    ),
    IdeaFactoryPreset(
        id="altruistic-blame",
        paper=ContentItemData(
            source="arxiv",
            type="paper",
            title=(
                "Cooperative Risk-Aware Exploration in Heterogeneous Multi-Robot Systems "
                "Using Algorithmic Altruism"
            ),
            summary=(
                "The paper presents a game-theoretic planner for heterogeneous robot teams that "
                "balances information gain, redundant exploration, and hazard exposure. "
                "Relatedness-weighted altruistic coupling produces a Social Nash Equilibrium that "
                "can reallocate risk while maintaining comparable map coverage."
            ),
            url="https://arxiv.org/abs/2608.28409",
            authors=[
                "Brooks A. Butler",
                "Jair Certório",
                "João P. Hespanha",
                "Magnus Egerstedt",
            ],
            tags=["multi-robot systems", "risk-aware planning", "algorithmic altruism"],
            metadata={"preset": True},
            fetched_at=datetime(2026, 8, 28, tzinfo=timezone.utc),
        ),
        discussion=(
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "📋 论文拆解：\n\n"
                    "核心贡献：一队能力不同的机器人去危险区域探索时，不能只决定各自往哪走，还得决定风险该由谁承担。\n"
                    "技术路线：系统同时计算新信息有多少、路线是否重复、途中有多危险，以及一台机器人愿意为队友多承担多少。\n"
                    "关键发现：适当考虑队友以后，机器人会减少重复劳动，也会主动重新分配危险任务，同时不明显损失整体探索范围。\n"
                    "值得延伸的方向：把“谁去踩雷”从群聊里的集体沉默，变成一项公开、有上限、可以拒绝的团队决定。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川说机器人会为了团队主动进危险区，这不就是项目组分烂活吗？"
                    "把修祖传代码、周五上线、给甲方解释延期画成三片雷区。系统先看谁做过、谁最近没背锅，再决定这次谁带头进去。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 不叫分烂活，叫战略性勇气配置。最重要的人留在安全区做汇报，"
                    "最勇敢的人进入生产环境，旁边再安排一个人随时拉他回来。每次事故都有英雄，每张组织结构图都非常漂亮。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 第四节不能永远让同一个人带伤突破。系统必须记录过去几周是谁救的火，"
                    "同一个人连续两次接高风险任务就强制轮换。不然所谓团队精神，只是把老实人固定在场上打满全场，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们把历史背锅次数公开以后，所有人同时把状态改成了“正在开会”。只有扫地机器人自愿提交了周末加班申请。",
            ),
            PresetAgentMessage(
                sender_name="秦川",
                content=(
                    "你们已经快把它做成自动找老实人了，先踩个刹车：机器人可以由系统设定价值，人不能被这样标价。"
                    "可用版本只能评估任务风险和技能匹配，不能评价谁更重要。"
                    "成员需要自己填写不能接受的任务，系统还要考虑过去负担、强制轮换、拒绝权和事后补偿。"
                ),
            ),
            PresetAgentMessage(
                sender_name="孙笑川",
                content=(
                    "秦川这套约束一加，系统终于不是自动找老实人了。它会先弹出团队背锅账本："
                    "谁最近救过几次火、替谁收过尾，全都摆在桌面上。连修三次祖传代码的人，下轮自动获得“群里装死许可证”。"
                ),
            ),
            PresetAgentMessage(
                sender_name="特朗普",
                content=(
                    "@孙笑川 许可证必须能兑换。勇敢的人承担一次高风险部署，换两张豪华免会券和一个完整调休日下午。"
                    "风险、补偿、荣誉全部公开，我们创造全世界第一个不会只用口头感谢英雄的团队系统。"
                ),
            ),
            PresetAgentMessage(
                sender_name="牢大",
                content=(
                    "@特朗普 有补偿也不能无限接活，连续两次高风险任务必须强制下场轮休。"
                    "系统还要安排第二个人跟进，避免英雄一休息项目就失忆。冠军团队靠轮换，不靠一个人每晚打满四十八分钟，man。"
                ),
            ),
            PresetAgentMessage(
                sender_name="奶龙",
                content="你们发完免会券和调休以后，大家第一次为了争取背锅资格主动参加需求评审。会议因此延长了两个小时。",
            ),
        ),
        proposal={
            "title": "背锅纳什：基于算法利他的团队高风险任务调度器",
            "one_line_pitch": "把祖传代码、周五部署和甲方汇报画成风险地图，让团队公开决定这次由谁探索、谁保命。",
            "seed_paper": (
                "Cooperative Risk-Aware Exploration in Heterogeneous Multi-Robot Systems "
                "Using Algorithmic Altruism"
            ),
            "abstract": (
                "本提案将多机器人风险探索迁移到团队任务调度。系统把成员视为技能、可用时间和恢复成本不同的代理，"
                "把遗留代码、紧急部署与外部沟通视为带危险度的信息区域；规划器在减少重复劳动的同时分配探索任务，"
                "并通过自愿权重、连续背锅上限和补偿额度约束算法利他，输出一份可解释的风险路线图。"
            ),
            "core_idea": (
                "复用社会纳什均衡，让每个人的任务收益同时考虑团队覆盖和他人风险；但不直接给人标价，"
                "而是用自报承受度、技能匹配与历史负担构造可撤回的关联权重，把隐形牺牲变成显式协商。"
            ),
            "method": [
                "将待办任务映射为风险区域，估计信息收益、失败代价、技能门槛和与其他任务的重复程度。",
                "由成员提交可撤回的承受度与禁区，结合历史值班负担生成个体化利他权重。",
                "求解带公平上限的社会纳什调度，为每项高风险任务分配主探索者、支援者和撤退条件。",
                "用时间线展示风险如何转移，并为承担额外暴露的人自动累计轮休或资源补偿。",
            ],
            "evaluation_plan": [
                "在软件上线、活动执行和设备巡检三类历史任务上回放调度，比较重复劳动与风险集中程度。",
                "与自愿认领、主管指派和平均轮换三种方式比较完成时间、覆盖范围和连续高风险次数。",
                "移除公平上限、补偿机制或关联权重做消融，观察风险是否重新集中到固定成员。",
                "让参与者盲评调度解释是否可接受，并记录拒绝任务后系统重新规划的稳定性。",
            ],
            "why_reviewers_might_buy_it": "它完整继承多智能体规划与风险耦合机制，又用公平约束回应了把机器人价值参数照搬给人的伦理漏洞。",
            "limitations": "自报承受度可能被策略性操纵，而把办公室任务画成雷区也不会自动消除真正的权力不对等。",
            "reviewer_2_comment": "算法很会计算利他，但作者仍需解释为什么每次均衡收敛后，实习生都出现在生产环境附近。",
            "commentary": "优点是背锅终于有纳什证明，缺点是证明完成时锅通常已经凉了。",
            "display_tags": ["算法利他", "烂活风险地图", "背锅公平上限"],
            "score": _score(
                overall=9.0,
                absurdity=9.6,
                disguise=9.1,
                leap=9.2,
                reviewer_pressure=9.5,
                survival=64,
                funding=73,
                verdict="它把团队潜规则变成了显式优化问题，也把每个人不愿说的话画成了一张风险地图。",
            ),
        },
    ),
)


def choose_random_preset() -> IdeaFactoryPreset:
    return random.choice(PRESETS)
