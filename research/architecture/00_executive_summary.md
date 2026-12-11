# SHUAMONE｜Global AI Discourse Observatory
## Research & Intelligence Architecture — Executive Summary

**研究基线：2026-12-11（UTC+8）｜研究范围：架构与证据审计，不是生产系统变更**

## 结论先行

当前系统不是“全球AI产业情报平台”的完整形态，而是一个小样本、公开来源、实体与词表确定性匹配的 Discourse MVP，另有一组独立、有限的生态证据切片。它已经具备真实采集、证据链接、确定性计数、日期快照和发布保护等关键底座，但目前的数据结构无法支持总体舆情、跨区域市场认知、真实采用、因果、公司排名或完整新兴议题发现。

本轮直接检查得到：生产来源注册表13条、其中启用8条；正式线上快照仍是2026-12-10，含357篇实体匹配文档，实体与主题同时匹配为CN 4篇、Global 70篇；CN缺Community证据，跨区域比较为 `insufficient_data`。一次自然调度运行成功，但仅验证已存在快照，并未生成2026-12-11新历史。因此“管线可运行”不等于“今日已发布新快照”。核验时仓库 `main` 与 `origin/main`一致，HEAD为 `faf2990`。

全球公开信息空间并非单纯“信息源太少”，而是信息生产机制结构性偏斜：官方源擅长说明发布者主张但不提供独立验证；平台API可提供有界元数据但受平台人群与算法影响；开发者社区不能代表全体用户；研究索引和评测有方法价值但覆盖及复现范围有限；媒体与社交平台的可用性、授权与正文范围各异。新增的独立媒体／聚合候选各有不同边界：TechAmerica.ai AI RSS 条款较明确但仍未明确研究性存储／分析授权；AIHOT 规则允许限定的内部非商业研究与私有缓存／同步，却是混合来源聚合器，公开／商业派生用途需书面授权；AI News (ypetit) 条款允许有限 Feed 使用与缓存，但所列端点返回 Page not found。六条 Media 记录无一完成生产级许可与端点闭环。GDELT 是首个官方明文授权研究／商业／政府用途无限制使用与再分发（须署名并链接）的登记来源，但授权只覆盖 GDELT 数据集，不覆盖被索引媒体的文章正文，DOC API 也只有 3 个月滚动窗口；它提供合法的新闻元数据／事件发现层，不能替代独立媒体的正文语义与许可验收。源数增长本身不解决偏差。

## 优先级判断

1. **第一优先：来源空间与运行状态可比性。** 优先新增并验收独立媒体、非单一社区样本；为每个来源留存来源身份、直接访问记录、实际字段、文本范围、robots/条款、历史范围、更新及失败状态。逐日保存固定来源集和匹配规则版本。若没有能合法稳定采集的替代社区/社交源，必须保留缺口，不能凑数。
2. **第二优先：未分类文档与分层主题。** 保留实体匹配但主题未命中的文档；先从可审计的确定性主题体系和人工抽样发现候选主题，不把向量聚类候选直接当正式主题。主题历史区分系统首次观察与可能的真实首次出现。
3. **第三优先：有界事件与证据关联。** 先把官方发布/研究/政策页面整理成可回链事件记录，再用独立媒体或评测材料交叉验证。事件不自动生成合作关系或因果。
4. **后置：人工叙事编码和比较研究。** 先确认来源、全文/摘录许可、事件对齐和可比语料，才做主体叙事比较；情感分析和公众认知结论暂不作为产品能力。
5. **暂不开发：图数据库、六个独立Dashboard、综合评分、自动化影响力/采用推断、付费X/未经授权社交采集。** 现阶段静态版本化证据包足够，缺的首先是证据密度和可比性而不是存储规模。

## 已直接核验的代表性全球来源

本轮读取到了多类候选的公开页面、Feed 内容或官方文档（核验日期 2026-12-11，具体 URL、字段范围和证据等级列于 `03_source_registry.*`）：OpenAI RSS、Google DeepMind RSS 与 Research、Google The Keyword AI RSS、Anthropic News 与 Research、DeepSeek News、Qwen Research、Z.ai Research、MiniMax Blog、Kimi News、ByteDance Seed博客页、Tencent Hunyuan Research、Baidu ERNIE Research、Xiaomi MiMo首页、arXiv API手册、Stanford HELM、LiveBench、OpenCompass、Artificial Analysis、OECD.AI数据页、欧盟AI Office、NIST AI RMF、Stanford CRFM FMTI。TechCrunch 的 RSS 2.0 内容和 robots 路径可读；但官方 RSS Terms of Use 只明确允许带 TechCrunch 署名及原文链接展示 Feed 内容，一般 Terms of Service 又广泛限制自动／人工提取、复制或分发。研究性存储与分析的适用范围未厘清，原始 HTTP 状态及删除机制也未验收，因此暂停其后续请求、采集和适配器开发，须先取得权威许可说明／法律审查确认。Ars Technica、MIT Technology Review 也未完成生产级端点与政策验收。另对 GitHub 官方文档及 OpenCompass Releases API 做了一次无凭据单页实时验收：HTTP 200、JSON、30 条、存在下一页和限流头；隔离采集器保留少量发布元数据，并明确 `discourseEligible=false`，不纳入生产 Discourse 计数。另直读 GDELT 官方 About 条款与 DOC 2.0 API 发布说明，并做一次无凭据 GET 探测（HTTP 200、`application/json`、5 条 ArtList 记录与 8 个字段）：官方明文允许无限制使用与再分发其数据集，是首个"可读＋明文授权可分析／再分发"同时成立的登记来源，但文章标题／正文的出版者权利独立、DOC API 仅 3 个月滚动窗口、item 级删除更正政策未见，故仍为隔离研究候选。读到页面内容不等于获准收集、长期自动采集或接入生产。

部分站点本轮工具访问失败或只找到研究索引：Mistral官方页面、Meta AI博客、V2EX Atom、Hacker News Firebase端点、X oEmbed文档、Reddit Data API政策页及Hugging Face Hub API文档。对于其中有既有项目审计材料的来源，引用既有材料并保留核验日期；其余记为待直连核验，不提升证据等级。阶跃星辰所查 `/research` URL返回404，不能改用猜测路径；MiMo页面可读但并非单独的结构化研究索引API。Hacker News Algolia Search API 文档本轮可读，显示 search_by_date、标签／数字过滤、分页和 item 元数据字段，并写明 10,000 请求/小时/IP；这是文档可读证据，不替代生产适配器运行记录或完整历史保证。GitHub 官方限流文档确认公开未认证请求 60 次/小时、认证用户 5,000 次/小时、GITHUB_TOKEN 每仓库 1,000 次/小时，并存在次级限流；OpenCompass Releases 端点另已完成一次无凭据单页实时调用（HTTP 200、JSON、30 条、分页与限流头），只用于隔离研究候选，不代表完整历史或生产授权。

## 研究边界

- 来源区域表示信息空间/发布渠道，不等于公司国籍、作者国籍、语言或读者总体。
- Search结果、行业目录和第三方Feed清单只用于发现候选；本次来源状态以原始URL直读或项目已保存的一手审计为依据。
- 2026-12-10快照、后续候选、全球来源页面当前读到的条目属于不同观察窗口，不做净增量拼接。
- 公开数据不能回答总体公众意见、未公开部署、企业内部使用、完整营收/市场份额、发布导致的采用或全球因果关系。

## 交付导航

- 观察对象和信息生产机制：`01_global_ai_discourse_observation_framework.md`
- 全球信息空间分类：`02_global_ai_information_space_map.md`
- 来源登记与覆盖矩阵：`03_source_registry.csv`、`03_source_registry.json`、`03_source_coverage_matrix.csv`、`03_source_coverage_analysis.md`
- 主题发现：`04_topic_discovery_and_evolution.md`、`04_topic_taxonomy.json`
- 统一证据模型：`05_unified_intelligence_data_model.md`、`05_data_schema.json`
- 叙事研究：`06_narrative_and_industry_analysis.md`
- 产品信息架构：`07_product_information_architecture.md`
- 分期计划：`08_implementation_roadmap.md`
- 研究缺口和决策：`09_research_gaps_and_decisions.md`
- Mermaid架构图：`10_architecture_diagram.md`
- 完整交付索引与校验状态：`11_research_delivery_index.md`

本目录只保存研究与目标设计，不更改生产来源注册表、管线、定时任务或历史快照。
