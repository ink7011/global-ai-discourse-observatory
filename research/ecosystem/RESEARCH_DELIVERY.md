# Global AI Ecosystem Intelligence — Research Delivery Index

## 状态与结论

**R0 研究设计与 R1 三样本纵向切片均已完成本地验收（2026-12-10）。** R1 已跑通“来源 → 实体 → 证据 → 事件 → 校验 → 静态读取”，并生成不可变日期快照、manifest 和原子 `latest`；尚未部署、提交或推送，未启动生产采集或自动调度，也未建成完整知识图谱。

本轮交付回答“如何从公开证据可靠构建研究数据”，不回答“哪家公司生态更强”。15 家范围保持为任务书指定的国际 5 家、中国 10 家；OpenAI、Alibaba/Qwen、DeepSeek 是方法试点，不是代表性抽样或公司比较。

## 12 项交付物索引

| # | 交付物 | 位置 | 当前结论 |
|---|---|---|---|
| 1 | Data Source Inventory | `SOURCE_INVENTORY.json`、`SOURCE_INVENTORY_CN_PART1.json`、`SOURCE_INVENTORY_CN_PART2.json` | 105 条登记；访问、字段、授权、历史、频率与限制分列；全部未启用生产采集 |
| 2 | Company-by-Company Source Map | `COMPANY_SOURCE_MAP.md` | 15 家逐家公司列出官方／平台第一方链接和缺口；OpenAI、Qwen、DeepSeek 六个许可来源已用于 R1 有界读取 |
| 3 | Entity Schema | `schemas/entity.schema.json`；`DESIGN_BLUEPRINT.md` §2 | 12 类实体，多角色、稳定 ID、外部标识归属、断言状态和证据要求 |
| 4 | Relationship Schema | `schemas/relationship.schema.json`；`DESIGN_BLUEPRINT.md` §3 | 8 类关系，方向、有效期、观察时间、证据质量与验证状态 |
| 5 | Event Schema | `schemas/event.schema.json`、`schemas/evidence.schema.json`；`DESIGN_BLUEPRINT.md` §4 | 10 类事件；发布时间／更新时间／发生时间／观察时间与精度分离 |
| 6 | Evidence and Verification Rules | `DESIGN_BLUEPRINT.md` §5 | 事实、推断、假设、缺失分开；明确商业证据、反馈链、隐私、修正和发布门槛 |
| 7 | MVP Information Architecture | `DESIGN_BLUEPRINT.md` §6 | 四视图共享筛选；默认事实图；可访问表格等价；无排名或生态分数 |
| 8 | Proposed Data Pipeline | `DESIGN_BLUEPRINT.md` §7 | 来源核验→有限读取→规范化→候选→独立校验→不可变发布；发现与事实分离 |
| 9 | Technical Architecture | `DESIGN_BLUEPRINT.md` §8 | JSON + Draft-07 Schema + Python + 静态只读派生数据；无图数据库／复杂后端 |
| 10 | API and Access Requirements | `DESIGN_BLUEPRINT.md` §9；机器清单 `platformAccessReferences` | 公开只读、最小字段、凭据只进 Secrets、真实限流；实测 API 不当稳定文档契约 |
| 11 | Known Data Gaps | `DESIGN_BLUEPRINT.md` §10；公司地图各缺口 | 社区、历史、身份、血缘、采用、商业、传播与反馈因果均保留不确定性 |
| 12 | Implementation Roadmap | `DESIGN_BLUEPRINT.md` §11 | R0 设计→R1 三样本切片→R2 关系事件→R3 MVP→R4 扩 12 家→R5 持续运行 |

## 来源清单统计（由离线测试直接读取文件计算）

| 指标 | 数量 | 不能解释为 |
|---|---:|---|
| 初始公司 | 15 | 原观察平台的实体缩减 |
| 来源登记 | 105 | 105 个已开发采集器 |
| 官方第一方入口 | 50 | 50 个稳定结构化 API；包含人工公开页面和受限读取，不是 API 数量 |
| 平台原生第一方入口 | 33 | 33 个已证实正式合作渠道；只描述平台来源归属，不证明合作 |
| 明确未确认项 | 22 | 对应社区／索引／归属不存在；未确认不等于不存在 |
| 非空 URL | 83 | 83 个均通过持续可用性或语义验收；只做过有限轮次检查，部分读取受限 |
| 启用生产采集 | 0 | 研发停滞；这是本阶段主动边界，不是运行失败 |

来源登记数量是本轮研究清单规模，不是公司间比较指标，更不是生态评分。50 与 33 是来源类别计数，不代表每家公司覆盖均等；22 个未确认项保留稳定 ID，但没有 URL、字段契约或生产读取承诺。

## 外部来源最终复核（2026-12-10）

- 对 83 个非空 URL 做了一轮公开 HTTP 批量检查，**80 个最终返回 200**。这是一次访问结果，不是持续可用性 SLA。
- MiniMax 国际平台首页返回 `307`，没有可用最终正文；保留官方身份登记，但标为 `limited_read`，事实读取改用单独复核的文档页。
- Seed OpenLab 出现代理隧道 `502`，保留 `limited_read`；代理失败不解释为网站不存在。
- Zhipu Research 在同一轮出现代理 `502`，随后独立重试为 `200 text/html`，最终 URL 不变且正文为 Research 索引；只登记可见标题、分类、显示日期和文章链接，不保留旧论文作者／会议字段声明。
- 对失效或语义不符的旧入口已删除 URL 并转为未确认，或更换为实际读取的新入口。HTTP 200 但跳至首页、无关文档或 HTML 错误页均不通过来源验收。
- Kimi Announcement feed 实测为 `application/rss+xml` 和 RSS 2.0 XML；MiniMax 两份国际文档实测为 `text/markdown`。这些只证明本次格式与正文相符。
- 本轮直接读取均为公开页面或公开只读响应；未读取私有凭据，未绕过登录、验证码、429、WAF 或其他访问限制，未调用需 key 的模型 API。

## R0 验收结论与未证明事项

R0 验收来源注册、证据边界、Schema 和实施方案；当时尚未建立真实生态事实。83 个入口仍有覆盖不均和访问限制，22 个未确认项仍需后续研究；单日链接检查不能保证未来有效。

经后续两次“继续”批准，R1 已按下述三样本有界范围实施。R0 的五份核心合同为实体、关系、事件、证据、来源清单；R1 新增 `schemas/slice.schema.json` 作为切片聚合合同，**当前共六份 Schema**。R1 的完成只证明本切片的真实证据链和本地技术闭环，不表示其余 12 家已建立事实数据。

## R1 三样本纵向切片：实际交付

原始有界研究记录：`data/ecosystem/r1-three-sample/collection.json`；独立离线发布器：`pipeline/ecosystem/publish.py`；切片合同：`schemas/slice.schema.json`。

| 样本 | 模型版本实体 | 公开项目／模型仓库实体 | 发布事件与证据边界 |
|---|---|---|---|
| OpenAI | GPT-6.1 Terra | `openai/openai-python` | 官方 Changelog 于 2026-10-26 明示 `Released GPT-6.1 Terra`；SDK 是独立项目，未被强行连接到该模型 |
| Alibaba/Qwen | Qwen-Image-2.1 | `QwenLM/Qwen-Image-2.1` | 官方文章显示 2026-09-20，并直接链接仓库；发布者能力描述未独立验证，`NOASSERTION` 未改写为标准 SPDX 许可证 |
| DeepSeek | DeepSeek-V3.2 | `deepseek-ai/DeepSeek-V3.2` | 官方公告显示 2025-12-01，并直接链接 Hugging Face 模型仓库；自报血缘标签未升级为已验证关系 |

每家公司各有 1 个公司实体、1 个模型版本实体和 1 个公开项目实体；合计 **9 个实体、3 条明确维护关系、3 个模型发布事件、7 条访问证据**。只使用六个许可来源 ID；7 条证据保存实际最终 URL、HTTP 状态、内容类型、语义检查、观察时间、响应字节数和完整响应 SHA-256，但不保存整页正文，也不声称永久网络档案。

`eventTime` 与 `observedAt` 分离。三个显示到日的发布日期只归一化为 UTC 日历日边界，不冒称知道精确发布时间；知识截止、仓库创建和平台更新时间没有替代模型发布日期。所有模型性能、竞赛和对比表述均保留为发布者自述。

### 本地静态读取

| 文件 | 验证结果 |
|---|---|
| `public/data/ecosystem/manifest.json` | 本地 HTTP 200；`sliceId=r1-three-sample-2026-12-10`，`observationDate=2026-12-10` |
| `public/data/ecosystem/latest.json` | 本地 HTTP 200、`application/json`、29,902 字节 |
| `public/data/ecosystem/snapshots/2026-12-10.json` | 本地 HTTP 200；与 `latest.json` 逐字节一致 |
| 快照 SHA-256 | `9c4fe03f06340b90ffd7c8f61f9c1c6c7b6f36a832c4e54394a6ea3c3fa8072c` |
| manifest 自身 SHA-256 | `7451e853fd05cb7bcea0c928efaa7af5cc839ff0f79e00b53f9e6fc58b4947d5` |

静态投影只包含 `verified_fact` 实体、关系和事件；合法推断候选可以留在原始研究记录，但默认不进入事实投影。没有 stars、forks、downloads、likes 等采用计数字段。`trendStatus=insufficient_data`、`comparisonStatus=not_applicable_no_company_ranking`、`isCompleteKnowledgeGraph=false`；生产采集、自动调度和凭据使用均为 false，复核状态保持 `schema_and_reference_validated_not_independently_human_reviewed`。

同日不同内容拒绝覆盖；manifest 摘要不符、`latest` 与日期快照不一致均拒绝；`--validate-only` 与 `--verify-existing` 不写文件。以上 HTTP 验证使用已关闭的临时 `127.0.0.1` 静态服务，只证明本地读取链路，不是生产 URL 或部署证明。

## 校验、复现与责任边界

- R1 切片与发布保护 **15/15 通过**：`tests/test_ecosystem_slice.py`。覆盖缺失／不可用证据、HTTP 200 但语义回退、平台 JSON 内容类型、API 与公开定位 URL 一致、来源注册与 R1 白名单、重复 ID、断链、推断冒充事实、商业证据、日期语义、必需模型参与者与维护关系、伪造生产／调度状态、无写入校验、原子重放、同日覆盖拒绝、篡改与 latest 不一致拒绝。
- 生态设计合同 **6/6 通过**：`tests/test_ecosystem_design.py`。验证六份 Schema 可编译且拒绝空对象，其中五份是 R0 核心合同、一份是 R1 切片聚合合同；同时验证 15 家覆盖、105 个唯一来源 ID、50／33／22 分类、83 个地图与清单一致的非空 URL 和全部生产采集关闭。
- 原平台回归独立通过：公共流水线 **28/28**，前端统计 **7/7**。这证明本轮测试下既有合同未被破坏，不证明原平台自然定时发布已经成功。
- 测试执行前的一次模块路径错误已改用绝对测试文件路径与显式 `PYTHONPATH` 修正；HTTP 验收中的计数器误报来自 `countersExcluded` 限制说明，后续通过结构化键检查确认没有采用计数字段，未删改真实限制说明或数据。
- 这些结果证明本轮代码合同和读取保护，不证明外部事实永久真实、外部链接永久有效、生产采集／部署、自动调度或完整知识图谱。
- 原 `data/dictionaries/entities.json`、原生产快照、前端、采集器、工作流和公开 API 均未修改。
- 当前研究文件尚未提交或推送；本地未跟踪 `.next-mvp-validation/` 仍是此前隔离构建产物，与本轮无关。

在仓库根目录复现：

```bash
python3 pipeline/ecosystem/publish.py --validate-only
python3 pipeline/ecosystem/publish.py --verify-existing
python3 -m unittest -v tests/test_ecosystem_slice.py tests/test_ecosystem_design.py
python3 -m unittest -v tests/test_public_pipeline.py
npm test
```

离线 Schema 校验使用 `package.json` 与锁文件显式固定的 Ajv **6.15.0**。每日工作流在离线测试前执行 `npm ci --include=dev`，并只读核验既有生态静态快照；这不为生态模块启用生产采集或自动调度。

## 下一次独立批准的起点

R2／R3 尚未开始。可在独立批准后选择扩展直接证据关系与时间事件，或先为三样本建立四视图 MVP；均不应自动启用生产采集、付费 API、登录制社区或扩展实体范围。15 家中其余 12 家的扩展仍属于 R4，不因 R1 完成而自动批准。

**最小 MVP 的最小单位是一条能回到原始证据的研究记录，而不是一张看似完整的生态图。**
