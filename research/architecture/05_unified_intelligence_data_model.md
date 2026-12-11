# Unified Intelligence Data Model｜统一研究情报数据模型

**研究基线：2026-12-11（UTC+8）｜状态：目标数据合同与迁移说明，不代表已部署统一生产管线**

## 1. 设计目标

本模型解决的不是“把所有信息放进一张图”，而是让每一条可公开发布的研究结论都能回答五个问题：

1. **谁**生产或被提及？
2. **什么**文档或事件被观察到？
3. **何时**发布、发生、更新或被观察？
4. **凭什么**支持该事实，实际读取了什么范围？
5. **不能推出什么**，缺失、受限和推断在哪里？

模型用于共享 Topic、Narrative、Company、Ecosystem、Market、Technology 六个研究视角。模块不是六套数据库；它们共享同一组可回链对象和版本化证据。

当前生产 `data/snapshots/*.json`、旧扁平主题和生态 R1 Schema 是历史／模块化合同。本文件提出统一目标，不通过改写旧快照实现迁移。

## 2. 事实层、研究层和缺失层分离

所有记录必须带 `assertionStatus`：

- `verified_fact`：在声明的文本范围、来源和时间内，可由证据直接支持。
- `inferred_relationship`：根据明确材料提出的关系推断，但不是直接陈述；默认不进入事实投影。
- `research_hypothesis`：待研究问题或解释假设，不能作为观察事实展示。
- `missing_information`：已识别但当前公开数据／访问权限不能支持的字段或链条。

此外，采集状态必须区分：

- `not_collected`：本次范围没有请求或没有纳入来源集合；
- `unknown`：来源或字段存在，但当前无法判断；
- `access_failed`：请求或页面读取失败；
- `empty_response`：来源返回空内容；
- `zero_observed`：来源有效读取，但在窗口内没有符合筛选条件的文档；
- `no_match`：有文档，但没有命中指定实体／主题；
- `restricted`：登录、OAuth、付费、条款或访问控制限制；
- `not_production`：研究直读或候选状态，没有进入生产采集。

这些状态不能在发布层统一压成数字 0。

## 3. 核心对象及边界

### 3.1 Source

描述一个具体内容容器或端点，不是抽象平台品牌。

最小字段：

- `sourceId`、`name`、`url`、`sourceType`、`publisherClass`；
- `discourseRegion`、`language`、`audience`、`entityScope`；
- `collectionMethod`、`collectionStatus`、`productionRelation`；
- `availableFields`、`textScope`、`historicalCoverage`；
- `robotsStatus`、`termsStatus`、`deletionStatus`、`rateLimitStatus`；
- `observedAt`、`lastVerifiedAt`、`evidenceRefs`、`inventoryRef`；
- `sourceVersion`、`supersedesSourceVersion`。

Source 的区域不等于发布者国籍；语言不等于用户国籍；平台元数据不等于实体归属。

### 3.2 Document

某来源上一次可定位的公开发布或平台记录。Document 是观察单位，不等于一条观点、一个事件或一个实体。

最小字段：

- `documentId`、`sourceId`、`externalId`、`url`；
- `title`、`language`、`textScope`、`publicSummary`、`exactExcerpt`；
- `publicationTime`、`updatedTime`、`observedAt`；
- `contentSha256`、`canonicalizationVersion`、`dedupeKey`；
- `entityMentions`、`topicAssignments`、`eventRefs`、`narrativeRefs`；
- `assertionStatus`、`collectionState`、`correctionRefs`。

标题、摘要、精确摘录和有限全文必须显式区分。标题命中不支持全文结论。

### 3.3 Entity

可被明确识别的公司、模型家族、模型版本、项目、机构、个人、应用、社区、媒体或政策主体。

最小字段：

- `entityId`、`entityType`、`canonicalName`、`aliases`；
- `externalIdentifiers`（平台、仓库、模型 ID）；
- `publisherOrOwnerEvidence`、`identityStatus`；
- `roles`、`validFrom`、`validTo`、`observedAt`；
- `assertionStatus`、`researchNote`。

别名命中不是身份合并；同名项目、模型和公司必须保留候选与消歧证据。原观察平台中国 10 家／海外 13 家和生态 15 家范围是不同 registry，不因统一模型自动合并或删减。

### 3.4 Topic

来自 `04_topic_taxonomy.json` 的版本化分类，分 `technology`、`industry`、`communication_framing` facet。每次 assignment 记录 `method`、`methodVersion`、`codingStatus`、`matchedAliases` 或人工编码和证据范围。

Topic 只说明文档可见内容，不自动说明主旨、立场、热度、性能或因果。

### 3.5 Technology

对文档中明确出现的方法、架构、组件、数据、推理或基础设施概念的规范化对象。

必须记录：

- `technologyId`、`name`、`topicId`；
- `description`、`versionContext`、`claimScope`；
- `modelOrEntityRefs`、`observedAt`、`evidenceRefs`；
- `assertionStatus`。

技术对象不是从模型名称推出来的路线，也不是从平台兼容性推断的技术血缘。

### 3.6 Event

“何时发生了什么”的可定位记录，类型包括模型／产品发布、研究发布、API 变化、价格／许可变更、政策公告、公开反馈、合作公告、集成或更正。

必须分开：

- `eventTime`：事件发生或发布的时间；
- `publishedTime`：文档发布／页面显示时间；
- `updatedTime`：页面更新；
- `effectiveTime`：政策、价格或接口生效；
- `observedAt`：本项目读取时间。

事件不自动创建 Relationship，不自动证明效果或因果。

### 3.7 Narrative

某一行动者在某一文档中提出的、可被定位和编码的表述。Narrative 不是情感分数，不由词频自动生成。

最小字段：

- `narrativeId`、`actorEntityId`、`documentId`；
- `exactExcerpt`、`framingTopicId`、`claimScope`；
- `eventId`（可选）、`codingStatus`、`codingMethod`、`codingVersion`；
- `researchNote`、`evidenceRefs`、`assertionStatus`。

MVP 可使用单一研究者人工编码，但必须如实标注 `human_coded_single_reviewer`，不能称独立复核或统计可靠性已建立。

### 3.8 Relationship

两个已识别实体之间有方向、有谓词、有时间和证据的关系，例如 `maintains`、`integrates`、`researches_with`、`announces_partnership`、`responds_to`、`references`。

最小字段：

- `relationshipId`、`sourceEntityId`、`targetEntityId`、`predicate`；
- `relationshipType`、`description`、`validFrom`、`validTo`；
- `observedAt`、`evidenceRefs`、`evidenceQuality`；
- `assertionStatus`、`researchNote`。

以下不能单独建立商业或采用关系：stars、forks、downloads、likes、API 兼容、技术共现、同场活动、同一平台出现、同名账号或时间相邻。

### 3.9 Evidence

证据是“这条记录实际能回到什么”的独立对象，不等于 URL 存在。

最小字段：

- `evidenceId`、`sourceId`、`documentId`、`url`；
- `publisher`、`title`、`publishedTime`、`observedAt`；
- `sourceClass`、`contentScope`、`accessStatus`；
- `claimSupport`、`limitations`、`contentSha256`；
- 可获取的 `access`：请求 URL、最终 URL、状态、Content-Type、语义检查、响应体字节、哈希范围；
- `archiveUrl`（只有真实存在时）；
- `assertionStatus`。

不应在没有真实证据时填充 HTTP 状态、正文哈希、归档 URL 或发布日期。无法读取的材料可以保存 URL 和 `access_restricted`／`not_retrieved`，不能写成已核验内容。

### 3.10 Snapshot / Collection / Correction

- **Collection**：本次运行的模式、source-set、窗口、凭据使用状态、审查状态和 run reference。
- **Snapshot**：某观察日的不可变派生数据，保存 `sourceSetHash`、taxonomy／schema 版本和 manifest。
- **Correction**：对旧记录的追加更正，必须指向被修正记录和新证据，不能静默覆盖。

## 4. 统一关系图（逻辑模型）

```text
Source ──publishes/hosts──> Document
Document ──mentions──> Entity
Document ──assigned_to──> Topic
Document ──describes──> Technology
Document ──records──> Event
Document ──contains──> Narrative
Entity ──participates_in──> Event
Entity ──relates_to──> Entity
Event ──supported_by──> Evidence
Narrative ──supported_by──> Evidence
Relationship ──supported_by──> Evidence
Document ──corrected_by──> Correction
Snapshot ──projects──> verified_fact records
```

逻辑边不自动代表事实边。只有关系对象自身有 `verified_fact` 和证据时，才进入默认事实投影。

## 5. 统一数据流和投影

```text
Source audit
  -> bounded collection or manual evidence review
  -> Document normalization and deduplication
  -> Entity candidate and identity verification
  -> Topic assignment / unclassified fallback
  -> Event, Technology and Narrative coding
  -> Relationship proposal and evidence validation
  -> verified_fact projection + inference/hypothesis/missing sidecar
  -> immutable snapshot + manifest + read-only views
```

### 默认事实投影

默认公开 JSON／表格只包含：

- 有可回链证据的 `verified_fact`；
- 其来源、观察时间、文本范围和限制；
- 统计所需的最小派生字段；
- 明确的 `insufficient_data`、`unknown` 和缺口信息。

### 研究侧车

推断关系、候选主题、人工待复核叙事、缺失字段和访问失败可保存在研究侧车，但必须有状态、方法和观察时间，且不能在 UI 文案中冒充事实。

## 6. 统计和比较合同

每个派生指标都要携带：

- `metricId`、`metricDefinition`；
- `sourceSetHash`、`window`、`region`、`language`、`sourceType`；
- `dedupeKey`、`taxonomyVersion`、`schemaVersion`；
- `numeratorDefinition`、`denominatorDefinition`；
- `value`、`unit`、`status`、`limitations`。

### 允许的描述性指标

- 某来源窗口内的实体匹配 Document Count；
- 某 Topic 的 Document／Mention／Source Count；
- 明确事件、关系、证据的数量；
- 运行成功／失败、来源可读／不可读和文本范围分布；
- 在同一 source-set 和分类版本下的有界变化。

### 默认禁止的派生

- “全球舆情”“中国公众意见”；
- 公司影响力、生态强弱、传播力总分；
- 通过 Stars、下载、点赞、文章数量推断采用或市场份额；
- 通过时间相邻推断发布导致讨论、讨论导致更新；
- 不同评测设置下的模型综合排名；
- 没有有效分母时的占比和 Attention Gap。

## 7. 版本、迁移和兼容策略

### 7.1 版本字段

每个发布包至少保存：

- `schemaVersion`；
- `sourceRegistryVersion`；
- `taxonomyVersion`；
- `canonicalizationVersion`；
- `collectionRunRef`；
- `sourceSetHash`；
- `observedAt`／`observationWindow`。

### 7.2 从旧系统迁移

1. 读取旧快照，不修改其字节和哈希；
2. 将旧来源 ID 映射为 Source，保留原验证文本和生产状态；
3. 将旧文档映射为 Document，明确 `textScope`；
4. 将实体命中映射为 EntityMention，而不是直接生成 Relationship；
5. 将旧主题命中映射到 `legacy` facet／taxonomy 版本；
6. 只有原始证据足够时才生成 Event、Technology 或 Narrative；
7. 新统一投影另发版本，并在 manifest 中说明迁移限制；
8. 旧快照继续可回读，不能被统一规则重算后覆盖。

### 7.3 生态 R1 兼容

R1 的 Entity、Relationship、Event、Evidence 合同可作为统一对象的来源适配器。R1 的三样本、9 实体、3 关系、3 事件和 7 证据原样保持其有界研究状态；转换不能增加事实、推断采用或补齐缺失来源。

## 8. 交付和验收

目标 Schema 文件为 `05_data_schema.json`；本说明提供其语义边界。最低验收：

- 所有对象 ID 在对象类型和命名空间内稳定唯一；
- 所有外部引用可解析，证据 URL 与 `documentId` 对应；
- 观察时间与事件／发布日期不混用；
- `textScope` 与可填充字段一致；
- `verified_fact` 不能没有证据；
- `inferred_relationship`、`research_hypothesis`、`missing_information` 不进入默认事实投影；
- Source 的访问失败、未请求、零观测和无匹配可区分；
- 统计的分子／分母、source-set 和去重键明确；
- corrections 追加而不覆盖旧记录；
- 旧生产快照、生产来源注册表和历史记录保持不变。

## 9. 当前不可回答的研究问题

即使统一模型完成，也不能仅凭公开来源回答：

- 全体用户、公众或企业的真实采用规模；
- 未公开合作、内部部署、收入和市场份额；
- 任何事件的因果影响；
- 某公司整体技术质量或生态价值；
- 受限／删除／未采集来源中的完整话语；
- 任何未经证据支持的个人身份、跨平台行为或组织关系。

统一模型提升的是可追溯性和缺口表达，不会把不可观察问题变成已观察事实。
