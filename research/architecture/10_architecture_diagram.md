# Architecture Diagram｜全球 AI Discourse Observatory 研究架构图

**状态：目标研究架构，不代表生产系统已实现。**

```mermaid
flowchart LR
  subgraph S[来源空间与来源合同]
    S1[Official<br/>官网 / RSS / 文档]
    S2[Technology Media<br/>原创报道 / Feed]
    S3[Developer Communities<br/>公开 API / Feed]
    S4[Research & Evaluation<br/>论文 / 评测 / 报告]
    S5[Commercial & Application<br/>价格 / 案例 / 产品目录]
    S6[Policy & Industry<br/>法规 / 备案 / 标准]
    S7[Social Discourse<br/>仅在授权与政策允许时]
    REG[Source Registry<br/>身份 / 区域 / 语言 / 字段 / 条款 / 历史]
  end

  S1 --> REG
  S2 --> REG
  S3 --> REG
  S4 --> REG
  S5 --> REG
  S6 --> REG
  S7 --> REG

  subgraph C[有界获取与证据留痕]
    AUDIT[访问核验<br/>最终 URL / 状态 / Content-Type / 正文语义]
    COLLECT[公开 API / RSS / 有界人工读取]
    STATE[状态区分<br/>未请求 / 失败 / 空响应 / 无匹配 / 零观测 / 受限]
    EVID[Evidence<br/>范围 / 时间 / 哈希 / 限制]
  end
  REG --> AUDIT --> COLLECT --> STATE
  COLLECT --> EVID

  subgraph N[规范化与研究对象]
    DOC[Document<br/>原生 ID / 文本范围 / 时间 / 去重]
    ENT[Entity<br/>身份 / 别名 / 角色]
    TOP[Topic Assignment<br/>technology / industry / framing]
    UNC[Unclassified<br/>保留未分类文档]
    EVT[Event<br/>发布 / 政策 / 产品 / 反馈]
    TECH[Technology<br/>版本化技术声明]
    NAR[Narrative<br/>人工编码 / 精确摘录]
    REL[Relationship<br/>有向关系 / 有效期]
  end
  COLLECT --> DOC
  EVID --> DOC
  DOC --> ENT
  DOC --> TOP
  DOC --> UNC
  DOC --> EVT
  DOC --> TECH
  DOC --> NAR
  ENT --> EVT
  ENT --> REL
  EVID --> EVT
  EVID --> TECH
  EVID --> NAR
  EVID --> REL

  subgraph V[版本、验证与发布]
    VALID[Schema / 引用 / 证据校验]
    ASSERT[断言状态隔离<br/>verified_fact / inference / hypothesis / missing]
    COMP[可比性合同<br/>source-set hash / 窗口 / taxonomy / 分母]
    SNAP[不可变快照与 Manifest]
    FIX[追加更正记录]
  end
  DOC --> VALID
  ENT --> VALID
  TOP --> VALID
  UNC --> VALID
  EVT --> VALID
  TECH --> VALID
  NAR --> VALID
  REL --> VALID
  EVID --> VALID
  VALID --> ASSERT --> COMP --> SNAP
  FIX --> SNAP

  subgraph P[研究视角与产品读取]
    P1[Topic Intelligence<br/>仅可比样本]
    P2[Narrative Intelligence<br/>原文 / 编码 / 事件对照]
    P3[Company Intelligence<br/>官方声明 / 事件]
    P4[Ecosystem Intelligence<br/>证据关系表]
    P5[Market Intelligence<br/>声明与未知，不推总体]
    P6[Technology Intelligence<br/>版本 / 评测设置]
    LEDGER[Evidence Ledger / 只读 JSON / CSV]
    GAP[Coverage & Unknowns<br/>insufficient_data 保持可见]
  end
  SNAP --> P1
  SNAP --> P2
  SNAP --> P3
  SNAP --> P4
  SNAP --> P5
  SNAP --> P6
  SNAP --> LEDGER
  COMP --> GAP
  STATE --> GAP
  REG --> GAP
```

## 图示解释

1. 每个入口以具体内容容器或端点登记；来源身份、发布者类别、语言、来源区域、历史范围和访问限制分别保存。
2. 搜索和第三方目录只能帮助发现候选。只有原始入口被读取并完成正文语义检查，才可升级其证据等级；来源核验仍不等于生产接入。
3. 采集端记录真实文本范围和状态。未请求、失败、空响应、零观测、无匹配和受限不能都编码为 0。
4. Document 是统一研究的中心对象；Entity、Topic、Event、Technology、Narrative、Relationship 均必须回到 Document／Evidence。
5. 未分类文档保留，使候选议题发现不依赖“只看已经命中词表的内容”。
6. `verified_fact`、推断、假设和缺失信息分别投影；只有证据支持的事实进入默认公开视图。
7. 比较必须绑定 source-set、观察窗口、taxonomy、文本范围和有效分母。条件不满足时保持 `insufficient_data`。
8. 静态 JSON、CSV、不可变快照和追加式更正优先；图数据库和大型 Dashboard 不是当前必要组件。
9. 六个 Intelligence 是共享证据上的研究视角，不是已经上线的六个功能模块。
