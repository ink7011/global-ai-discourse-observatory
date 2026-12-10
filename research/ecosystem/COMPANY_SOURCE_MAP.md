# Company-by-Company Source Map

**研究核验日：2026-12-10｜状态：设计阶段，未启用生产采集。**

本图覆盖 15 家初始公司，不是原公共话语观察平台的实体删减或替换。每条来源的完整字段、访问方式、API 依据、授权、历史可行性、建议频率、限制和缺失信息见三份机器可读清单：

- `SOURCE_INVENTORY.json`：国际 5 家，28 条。
- `SOURCE_INVENTORY_CN_PART1.json`：Alibaba/Qwen、DeepSeek、Zhipu、MiniMax、Moonshot，41 条。
- `SOURCE_INVENTORY_CN_PART2.json`：ByteDance Seed、Tencent、Baidu、StepFun、Xiaomi，36 条。

合计 **105 个稳定来源 ID**：50 条官方第一方入口、33 条平台原生第一方入口、22 条未确认项；其中 83 条具有非空 URL，生产采集仍为 0。入口数量只表示本轮登记工作，不表示生态规模或质量。最终审查同时检查 HTTP 响应与正文语义：重定向到首页或无关正文、404、邀请页均不能冒充目标文档、论坛历史或 API 契约。无法复核的旧入口已撤回字段断言并转为未确认项，不表示对应社区、接口或索引不存在。

“已核验”仅指本轮实际读取的官方页面、平台页面或公开只读响应，不证明完整历史、所有字段长期稳定或未来可持续自动采集。

**R1 有界切片补充：** OpenAI、Alibaba/Qwen、DeepSeek 三样本另对 `openai_developers`、`openai_github`、`qwen_research`、`qwen_github`、`deepseek_news`、`deepseek_huggingface` 六个许可来源做了手动公开读取，形成 7 条证据。读取记录位于 `../data/ecosystem/r1-three-sample/collection.json`，验收与复现方式见 `RESEARCH_DELIVERY.md`。这不改变任何来源的 `enabledForCollection=false`，也不是持续采集。

## 1. OpenAI（优先样本）

- 官方：[开发者门户](https://developers.openai.com/)、[Models List API 文档](https://developers.openai.com/api/reference/resources/models/methods/list)、[Research](https://openai.com/research/)。
- 平台第一方：[GitHub `openai`](https://github.com/openai)、[Hugging Face `openai`](https://huggingface.co/openai)。
- 社区：[Developer Community](https://community.openai.com/)。
- 深化入口：模型列表可记录当前 `id`、`created`、`owned_by`、可选 `shutdown_date`；开发者文档提供 changelog／deprecations。API key 未使用。
- 边界：模型列表不是完整历史；社区直读、公开历史及 RSS／JSON 能力未确认。

## 2. Anthropic

- 官方：[Claude API](https://platform.claude.com/docs/zh-CN/api/overview)、[Research](https://www.anthropic.com/research)、[News](https://www.anthropic.com/news)、[Claude Community](https://claude.com/community)。
- 平台第一方：[GitHub `anthropics`](https://github.com/anthropics)、[Hugging Face `Anthropic`](https://huggingface.co/Anthropic)。
- 边界：社区落地页可核验，不等于 Discord／Reddit 内容可采集；Hugging Face 组织存在不代表 Claude 权重开放。

## 3. Google DeepMind / Google AI

- 官方：[Gemini API Reference](https://ai.google.dev/api?hl=zh-cn)、[DeepMind Research](https://deepmind.google/research/)、[Google AI Forum](https://discuss.ai.google.dev/c/gemini-api/4)。
- 平台第一方：[GitHub `google-deepmind`](https://github.com/google-deepmind)、[Hugging Face `google`](https://huggingface.co/google)。
- 边界：Gemini API、DeepMind 研究与 Google Hugging Face 组织分开登记；Hugging Face 归属写 Google，不擅自改称独立 DeepMind 组织。
- 缺口：Gemini 文档和论坛的部分公开直读能力、历史接口未确认。

## 4. Meta AI

- 官方：[Meta Model API](https://dev.meta.ai/docs/overview)。
- 平台第一方：[GitHub `meta-llama`](https://github.com/meta-llama)、[Hugging Face `meta-llama`](https://huggingface.co/meta-llama)。
- 边界：托管 Model API、开放权重、代码许可证与模型许可证是不同问题；llama.cpp 不自动归属 Meta。
- 缺口：当前可完整读取的官方研究索引、综合官方互动论坛／Discord 未确认；旧 Llama 社区与活动链接重定向后的正文不足。

## 5. Mistral AI

- 官方：[开发者文档](https://docs.mistral.ai/)、[News](https://mistral.ai/news/)、[News RSS](https://mistral.ai/news/rss)、[Discord 邀请](https://discord.com/invite/mistralai)。
- 平台第一方：[GitHub `mistralai`](https://github.com/mistralai)、[Hugging Face `mistralai`](https://huggingface.co/mistralai)。
- 边界：旧 `/community/` 页面现为 404；错误页导航可定位 Discord 邀请，但邀请页只显示名称，不能证明有效加入条件、公开历史或 API 权限。RSS 仅覆盖当前 feed 窗口；模型许可证逐个仓库判断。

## 6. Alibaba / Qwen（优先样本）

- 官方：[Qwen 官网（原 Developers 入口的重定向目标）](https://qwen.ai/)、[Qwen Research](https://qwen.ai/research)、[旧版 Qwen Blog](https://qwenlm.github.io/)、[Qwen Community](https://qwen.ai/community)、[Alibaba Cloud Model Studio 模型服务概览](https://www.alibabacloud.com/help/en/model-studio/model-service-overview)。
- 平台第一方：[GitHub `QwenLM`](https://github.com/QwenLM)、[Hugging Face `Qwen`](https://huggingface.co/Qwen)。
- 深化入口：研究与发布页、GitHub 仓库及 Hugging Face 实测公开模型元数据；阿里云当前模型服务概览可作产品／接入证据。
- 边界：旧 `/developers` 已重定向到首页，旧阿里云文档已重定向到控制台，不再保留旧模型／定价表字段。Qwen、阿里云 Model Studio、账号 OAuth 与模型 API 不可混为一体；Discord 历史未确认；旧博客与当前研究页不混写时间。

## 7. DeepSeek（优先样本）

- 官方：[API Docs](https://api-docs.deepseek.com/)、[News](https://www.deepseek.com/news)、[Agent Integrations](https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code/)。
- 平台第一方：[GitHub `deepseek-ai`](https://github.com/deepseek-ai)、[Hugging Face `deepseek-ai`](https://huggingface.co/deepseek-ai)、[Harness 项目 Discussions](https://github.com/deepseek-ai/deepseek-harness/discussions)。
- 深化入口：模型／API 文档、集成指南、Harness 项目公开讨论、公开仓库与模型仓库元数据。
- 边界：旧 Harness 文档 `/en/community` 已返回 404，改用实际可读的 GitHub 项目讨论；当前只登记公开页面，不宣称 GraphQL API 权限。Claude Code 配置只支持技术兼容／集成，不是 DeepSeek–Anthropic 正式合作证明；Harness 社区不是公司全量论坛；统一官方开发者论坛未确认。

## 8. Zhipu AI / GLM

- 官方：[BigModel 文档](https://docs.bigmodel.cn/cn/guide/start/model-overview)、[智谱开放平台](https://open.bigmodel.cn/)、[Z.ai 国际文档](https://docs.z.ai/)、[Research](https://www.zhipuai.cn/en/research)。
- 平台第一方：[GitHub `zai-org`](https://github.com/zai-org)、[Hugging Face `zai-org`](https://huggingface.co/zai-org)。
- 边界：旧“模型列表”链接重定向到模型介绍，不再声称列表／分页接口；旧 GLM Coding Plan 仓库及 Discussions 均为 404，已转为未确认候选，不猜替代项目。Research 仅登记当前索引中的文章标题、分类、显示日期和文章链接，不补猜论文作者、会议或完整历史；批量检查中的一次代理 502 后已重读为 200 且正文主题相符，暂时失败不等于来源不存在。Zhipu、Z.ai、GLM、BigModel 及历史 THUDM 项目分别记录归属；国际／中国产品不默认共享账号和接口范围。

## 9. MiniMax

- 官方：[国际平台](https://platform.minimax.io/)、[国际 API Overview](https://platform.minimax.io/docs/api-reference/api-overview.md)、[国际 List Models API](https://platform.minimax.io/docs/api-reference/models/openai/list-models.md)、[中国模型调用文档](https://platform.minimax.cn/docs/guides/text-generation)、[中国 List Models API](https://platform.minimax.cn/docs/api-reference/models/openai/list-models)、[MiniMax Research（原 `/research` 重定向到 `/blog`）](https://www.minimax.io/blog)。
- 平台第一方：[GitHub `MiniMax-AI`](https://github.com/MiniMax-AI)、[Hugging Face `MiniMaxAI`](https://huggingface.co/MiniMaxAI)、[Discord 邀请](https://discord.com/invite/minimax)。
- 边界：国际接口已按当前文档改为 `GET /v1/models` 及 `id/object/created/owned_by`；中国页只登记实际可见的认证与操作说明，完整响应 Schema 未确认。国际平台首页批量检查出现 307，正文能力以单独直读文档为准。国际站和中国站的账号、模型 ID、接口与计费分开；Discord 历史／成员／Bot 权限未确认，不采集。

## 10. Moonshot AI / Kimi

- 官方：[Kimi 中国开放平台](https://platform.kimi.com/)、[中国 API 快速开始](https://platform.kimi.com/docs/get-api-key)、[Kimi 全球平台](https://platform.kimi.ai/)。
- 平台第一方：[GitHub `MoonshotAI`](https://github.com/MoonshotAI)、[Hugging Face `moonshotai`](https://huggingface.co/moonshotai)。
- 社区：[Kimi Forum](https://forum.moonshot.ai/)、[Announcement RSS](https://forum.moonshot.ai/c/announcement/5.rss)。
- 边界：中国／全球平台已分别更新到当前公开域名，账号与接口范围仍分开。论坛与 Announcement RSS 已在新域名直接复核；旧 `www.kimi.com/forum` 和 RSS 均重定向首页，不再是证据。当前模型列表 API 正文未确认，旧字段已撤回；RSS 只覆盖当前 feed 窗口，综合研究索引未确认。

## 11. ByteDance / Seed

- 官方：[Seed 官网](https://seed.bytedance.com/zh/)、[Seed OpenLab](https://seed.openlab.org.cn/)、[火山方舟当前模型目录](https://docs.volcengine.com/docs/ark/model-list?lang=zh)。
- 平台第一方：[GitHub `ByteDance-Seed`](https://github.com/ByteDance-Seed)、[Hugging Face `ByteDance-Seed`](https://huggingface.co/ByteDance-Seed)。
- 边界：Seed、豆包、火山方舟与其他字节产品不是同义词；模型目录不能自动归属全部模型给 Seed，也不是旧模型列表 API。旧官网 `llms.txt` 返回 HTML 404，已转为未确认。OpenLab 项目合作页不等于综合开发者论坛；综合官方论坛未确认。OpenLab 最终 HTTP 复查遇到代理 502，只标记本轮无法重复读取及字段待复核，不据此断言网站不存在。

## 12. Tencent / Hunyuan

- 官方：[混元产品文档](https://cloud.tencent.com/document/product/1729)、[混元社区](https://hunyuan.tencent.com/community)、[Research](https://hunyuan.tencent.com/research)。
- 平台第一方：[GitHub `Tencent-Hunyuan`](https://github.com/Tencent-Hunyuan)、[Hugging Face `tencent`](https://huggingface.co/tencent)。
- 边界：旧 DescribeModelList URL 返回 200 却重定向到即时通信回调正文，已判定语义校验失败并撤回接口字段；当前模型列表 API 未确认。产品文档另明确提示向 TokenHub 迁移，不能混用新旧平台能力。云模型列表、开源仓库和 Hunyuan 模型家族分开；Hugging Face 多模型家族不全部归为 Hunyuan；综合技术讨论索引及反馈回应链未确认。

## 13. Baidu / ERNIE

- 官方：[千帆平台](https://cloud.baidu.com/product/qianfan.html)、[ERNIE Blog](https://ernie.baidu.com/blog/zh/posts/)。
- 平台第一方：[GitHub `PaddlePaddle`](https://github.com/PaddlePaddle)、[Hugging Face `baidu`](https://huggingface.co/baidu)。
- 边界：旧模型列表、开发者社区和 `llms-full.txt` 入口均返回 404，已转为未确认项，不再保留 `/v2/models` 或响应字段声明。只把明确 ERNIE 仓库归入目标范围，不能把整个 PaddlePaddle 组织归为 ERNIE；产品页展示的模型／客户信息不自动成为采用或合作证据。
- 缺口：Hugging Face `paddlepaddle` 对 ERNIE 的官方归属未独立确认，因此未把它登记为官方入口。

## 14. StepFun

- 官方：[开发者文档](https://platform.stepfun.com/docs/zh/welcome)、[Chat Completions API](https://platform.stepfun.com/docs/zh/api-reference/chat/chat-completion-create)、[Research](https://www.stepfun.com/research)。
- 平台第一方：[GitHub `stepfun-ai`](https://github.com/stepfun-ai)、[Hugging Face `stepfun-ai`](https://huggingface.co/stepfun-ai)。
- 边界：旧 `llms-full.txt` 返回未找到页面，已转为未确认项；Chat Completions 页面不再被误标为模型／生命周期列表 API，旧列表字段声明已撤回。OpenAI 兼容是技术接口特征，不是与 OpenAI 的正式合作；综合公共开发者论坛未确认。

## 15. Xiaomi / MiMo

- 官方：[MiMo 产品与研究主页](https://mimo.xiaomi.com/zh/)。
- 平台第一方：[GitHub `XiaomiMiMo`](https://github.com/XiaomiMiMo)、[Hugging Face `XiaomiMiMo`](https://huggingface.co/XiaomiMiMo)。
- 边界：旧 Docs、MiMo-V2 API 和 integrations 三个入口均返回 404，API 概览与集成文档已转为未确认项。当前主页可见部分产品系列、研究和博客条目，但不能替代独立完整研究索引或 API 参考。MiMo-V2、Omni、TTS 等不自动视为同一模型家族；GitHub 组织不等于综合社区。
- 缺口：综合官方互动社区、独立完整研究索引、当前 API 文档、集成文档及公共模型列表／历史接口未确认。

## 跨公司来源使用规则

1. **官方第一方**能支持其明确自我声明；**平台第一方**还需平台认证或官方链接；**第三方**只支持该第三方陈述。
2. **HTTP 200 不等于字段、语义或归属验证**。重定向后的正文必须与来源名称相符；无关正文和首页回退不通过。文档化 API 与本轮实测公开 API 分开登记；后者不承诺稳定 schema。
3. **模型计数、stars、downloads、likes、followers、社区成员数**均不用于排名、采用量或生态质量。
4. **公开集成配置不等于商业合作**；只有明确合作表述才能支持 commercial 关系。
5. **缺失即为缺失**：未确认不表示不存在；没有 URL 时不补猜。
6. **完整字段以机器清单为准**。本图的链接摘要不能替代每条来源的访问与限制记录。
