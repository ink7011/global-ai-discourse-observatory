# Research Delivery Index｜研究交付索引

**项目：SHUAMONE｜Global AI Discourse Observatory**
**研究基线：2026-12-11（UTC+8）**
**状态：研究与目标架构交付；来源登记扩至 45 条，新增 GDELT 官方开放许可与端点证据、三个媒体／聚合候选；新增隔离 GitHub Release 研究采集器与测试；未更改生产系统、未提交或部署。**

## 一、核心结论

当前产品是一个有界公开来源、确定性匹配和不可变快照的 Discourse MVP，另有独立的三样本生态证据切片。正式 2026-12-10 快照为 357 篇实体匹配文档、CN 4 / Global 70 篇实体与主题同时匹配文档、7 个成功来源；跨区域比较仍为 `insufficient_data`。自然调度运行成功但只验证了已存在快照，没有产生 2026-12-11 新历史。

全球公开信息空间的缺口不是只靠增加来源数量就能解决：官方渠道说明发布者声明，但不等于独立验证；媒体来源需补完整端点与政策核验；HN／V2EX 仅代表各自有界社区；X 免费 oEmbed 探测没有获得有效话语文档；平台元数据、研究索引、政策页面和商业案例各有不同证据边界。公开数据目前不支持公众总体意见、真实采用率、市场份额、传播因果或公司影响力排名。

## 二、交付物目录

| 文件 | 内容与用途 |
|---|---|
| `00_executive_summary.md` | 现状、优先级、来源调查结论与完整导航 |
| `01_global_ai_discourse_observation_framework.md` | 观察对象、主体角色、证据层次和 FQ-01 至 FQ-06 研究问题合同 |
| `02_global_ai_information_space_map.md` | Official、Media、Social、Community、Research、Commercial、Policy 七类信息空间及获取限制 |
| `03_source_registry.json` | 45 条候选／审计来源结构化登记；保留直接读取、项目既有审计、失败和未核验的不同状态 |
| `03_source_registry.csv` | 与 JSON 一致的 45 行来源表，方便人工审阅和筛选 |
| `03_source_coverage_matrix.csv` | 按来源类型、区域、语言、机制、证据等级和生产状态组织的 45 行覆盖矩阵 |
| `03_source_coverage_analysis.md` | 真实覆盖情况、证据等级、来源结构缺口、比较边界和后续验收门槛 |
| `04_topic_discovery_and_evolution.md` | 主题候选生命周期、未分类文档、可比性、统计口径和人工验收流程 |
| `04_topic_taxonomy.json` | 三个 facet 的建议分类草案；明确未部署生产，含定义、纳入／排除例和 legacy mapping |
| `05_unified_intelligence_data_model.md` | Source、Document、Entity、Topic、Technology、Event、Narrative、Relationship、Evidence、Snapshot 的统一合同与迁移边界 |
| `05_data_schema.json` | Draft-07 目标研究包 JSON Schema，不代表生产统一管线已实现 |
| `06_narrative_and_industry_analysis.md` | 叙事编码、事件对齐、反馈链和产业证据分层的方法与输出 |
| `07_product_information_architecture.md` | 当前产品真实形态、建议页面地图、数据状态文案与展示边界 |
| `08_implementation_roadmap.md` | 从来源验收到 taxonomy、事件、叙事、市场／技术和产品扩展的分期依赖 |
| `09_research_gaps_and_decisions.md` | 事实基线、12 项结构缺口、不可由工程填平的问题和后续决策点 |
| `10_architecture_diagram.md` | Mermaid 目标研究架构图和图示解释 |
| `pipeline/research_free_sources.py` | 隔离的无凭据 OpenCompass Releases 元数据研究采集器；单页、无重试、失败关闭，不进入生产 Discourse 管线 |
| `tests/test_research_free_sources.py` | 12 项离线测试：字段白名单、窗口、去重、HTTP/限流、传输失败、URL/响应大小和输出路径保护 |

## 三、来源证据说明

来源注册表共 45 条，但这不是“45 个已验证来源”或“45 个生产来源”。本轮记录包括：

- 公开页面／Feed 内容直接读取的有限证据；
- 官方 API／政策文档或研究页面的文档级读取；
- 既有项目来源审计；
- 本次访问失败、加载壳或结构读取不完整；
- 仅为候选且未直接核验的入口。

例如，TechCrunch 的 Feed 内容、robots 路径及官方 RSS Terms of Use／一般 Terms of Service 已读取；RSS 展示许可与一般自动／人工提取限制对研究存储和分析的适用范围未厘清，原始 HTTP 状态／响应头及删除机制未验收，因此当前停止后续请求、采集和适配器开发，须先取得权威许可说明／法律审查确认。Ars Technica 的 AI RSS 页面本次返回结构化 RSS 内容（含 title、link、creator、pubDate、category、guid、description、content:encoded 等字段，且 `content:encoded` 中有全文 HTML），但响应片段不暴露原始 HTTP 状态／响应头；其 RSS 索引页和条款仍因人机验证无法直接读取，robots.txt 此前也未能读取，均未尝试绕过。由于未核实条款和研究许可，不采集、不存储、不开发适配器。MIT Technology Review 的官方 Terms 明确覆盖 RSS feeds，禁止自动或手动监控、提取、复制或分发服务数据，仅说明公共搜索引擎建立公开可搜索索引的有限例外，没有研究用途例外；因此不得未经明确许可进行收集或开发。TechCrunch、Ars、MIT 三者均不据此称为生产可用。另新增三个媒体／聚合候选：TechAmerica.ai AI Feed 直接读到 RSS 2.0 与官方 RSS Terms，条款允许带署名与原文直链的标题／短摘要展示，但未明确研究性存储／分析授权；AIHOT 官方 RSS 直接读到 50 条条目，规则 v1.1 允许限定的个人非商业研究、公益项目和组织内部研究／情报及合理私有缓存，但它是混合来源聚合器，公开报告／数据库／客户交付需书面授权且须同步删除更正；AI News (ypetit) 官方 Terms 允许有限 Feed 使用与缓存并规定至少 5 分钟轮询间隔，但所列 `https://ai-news.ypetit.net/feed.xml` 返回 Page not found，端点未验收。六条 Media 记录无一完成生产级许可与端点闭环。Mistral、Meta AI 等未直接核验项保持候选状态。新增 Anthropic／Google DeepMind Research、HELM、LiveBench、OpenCompass、Artificial Analysis 和 HN Algolia API 来源记录只代表各自页面、项目或文档的有限读取证据；其中评测结果不自动可比，Artificial Analysis 页面明确无公开 API，HN 文档不保证搜索完整历史。GitHub 官方限流文档与 OpenCompass Releases 端点均已完成一次无凭据单页实时验收：HTTP 200、`application/json`、30 条、存在下一页／最后一页 Link 及 `x-ratelimit-remaining=56`；但该响应不证明完整历史、API 元数据许可、删除语义或生产授权。

另新增 GDELT DOC 2.0 API 研究登记：官方 About 页明文允许任何学术／商业／政府用途无限制、无费用使用数据集，可再分发／重托管／镜像（须引用 GDELT Project 并链接项目站），是首个同时具备可读端点与明文授权的登记来源；官方 DOC 2.0 API 发布说明直读到参数、模式、格式与 3 个月滚动窗口，一次无凭据 GET 返回 HTTP 200、`application/json; charset=utf-8`、5 条 ArtList 记录与 8 个字段。但授权对象是 GDELT 数据集，文章标题、正文与图片的出版者权利独立，publisher URL 只是 provenance；DOC API 仅 3 个月滚动窗口，官方 API 文档未给专属配额条款，item 级删除／更正政策未见。它是合法的新闻元数据／事件发现层，不解决 Global 独立媒体正文语义与许可验收，也不改变 `insufficient_data`。

来源可读不等于已检查 robots／条款／删除策略，不等于可长期自动采集或已接入生产。

## 四、主要结论和不做事项

1. 当前优先补来源空间和可比性元数据、Global Media 端点验收、未分类文档与分层 Topic。
2. 官方事件登记和证据包是低复杂度的后续方向；Narrative 对照依赖同事件的多来源证据，不宜提前做自动分析。
3. 现有公开数据不支持公众总体、真实采用、营收／市场份额、因果影响、完整扩散网络或公司总排名。
4. 不把 GitHub Stars、下载量、媒体提及、普通互动或 API 兼容当作采用、影响力或合作证据。
5. 不引入图数据库、六套独立 Dashboard、自动影响力评分、付费 X、未授权 OAuth 或访问限制绕过。
6. 本轮未修改生产 `data/dictionaries/sources.json`、采集器、工作流、正式快照、公开 API、前端或部署；也未提交／推送研究文件。

## 五、校验状态

- 来源注册表 JSON、主题 taxonomy JSON、统一数据 Schema JSON：语法解析通过。
- 来源注册表 JSON 与 CSV：已从 JSON 重新生成；45 条记录、23 个字段，列表字段以分号加空格规范化；逐字段语义一致性复验通过。GitHub REST 文档与 OpenCompass Releases 记录已补充一次无凭据、单页实时响应证据；TechAmerica、AIHOT 与 AI News 也已补充 Feed／条款读取状态；GDELT 官方条款与 DOC 2.0 API 发布说明已直读并完成一次无凭据 HTTP 200 JSON 探测。这些记录仍保持研究候选，不是生产授权。
- 来源覆盖矩阵：45 行、17 个字段，所有 sourceId 唯一且与注册表完全对应；HN Algolia 文档研究记录为 `research_verified_not_enabled`，明确区别于生产适配器 `hn_algolia`。
- TechCrunch 最新条款核验已更新注册表和研究说明：RSS 展示许可与一般自动提取限制的适用范围未厘清；暂停后续请求、采集与适配器开发，待权威许可说明／法律审查。
- 主题 taxonomy：3 个 facet、19 个唯一 topicId。
- 完整 17 件架构交付文件：已再次检查存在且非空；隔离采集器和测试另列为研究工程文件。
- AIID 条款与排除范围字段更新、TechAmerica、AIHOT、AI News 与 GDELT 候选补充后，重新从最新 JSON 生成来源 CSV，并再次校验：45 条 × 23 字段逐字段一致；覆盖矩阵 45 行 × 17 字段，sourceId 唯一且与注册表集合完全相同；所有架构 JSON 均可解析。
- 最新一轮复验：自定义扫描确认 17 项架构文件均非空且无尾随空格／制表符；`git diff --check` 未报告已跟踪差异问题。注意研究目录仍为未跟踪状态，Git 的 diff 检查不覆盖未跟踪文件。
- Draft-07 Schema：使用项目 Ajv 6.15.0 只读编译并验证了最小结构样例；空对象被拒绝（22 项错误），符合 Schema 的必填约束；最小有效研究包通过。Ajv 输出 Draft-07 `id` 与 `$id` 的兼容性提示；Schema 文件本身未改写。
- 隔离免费来源管线：`pipeline/research_free_sources.py` 已通过语法检查；`tests/test_research_free_sources.py` 的 12 项离线测试和全套 69 项测试均通过。真实无凭据 dry-run 仅请求 1 页，返回 30 条、窗口内 4 条，发现下一页但不跟进；输出为 `ok_bounded_page`、`candidate: null`、`discourseEligible: false`。未写候选文件，未接入生产。
- 最近一次结构复验发现并修复来源 CSV 中两个 JSON 列表字段曾被写成 Python 列表表示的问题；已按 `; ` 序列化后重新从 JSON 生成，45×23 个字段逐值对齐。
- 未执行生产回归、部署、来源采集或生产数据更改；因为本轮是研究目录交付，且生产代码未变。

## 六、建议后续顺序

1. 用户单独批准后，优先完成一条 Global 独立媒体来源的端点、字段、访问政策与删除处理核验；不通过则保留缺口。
2. 再单独评估 source-set 与运行状态元数据是否进入生产，确保旧历史不可变。
3. 在固定样本中建立 `unclassified` 回退和版本化分层 taxonomy；新分类不能静默重算旧快照。
4. 只有出现官方、媒体、研究／社区同事件证据后，才考虑单人 Narrative 编码试点，并明确未双人复核。
5. 付费 API、OAuth、新凭据、生产来源接入、部署和扩大范围都需另行明确批准。
