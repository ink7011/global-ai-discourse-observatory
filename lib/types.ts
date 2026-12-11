export type Region = "cn" | "global";
export type SourceType = "social" | "media" | "official" | "community";

export type Evidence = {
  id: string;
  title: string;
  source: string;
  sourceId?: string;
  sourceType: SourceType;
  publishedAt: string;
  url: string | null;
  demo: boolean;
  entities?: string[];
};

export type Keyword = {
  id: string;
  canonical: string;
  chinese?: string;
  aliases: string[];
  documentCount: number;
  mentionCount: number;
  sourceCount: number;
  companies: string[];
  models: string[];
  distribution: Record<SourceType, number>;
  evidence: Evidence[];
  demo: boolean;
};

export type SourceStatus = {
  id: string;
  name: string;
  sourceType: SourceType;
  region: Region;
  status: "ok" | "failed" | "not_integrated";
  enabled: boolean;
  integrated: boolean;
  documentCount: number;
  lastSuccessfulCollection: string | null;
  url?: string;
  notes: string;
  error?: string;
  metadataWarning?: string;
};

export type ReviewDocument = {
  id: string;
  title: string;
  url: string;
  sourceId: string;
  source: string;
  sourceType: SourceType;
  publishedAt: string;
  region: Region;
  textScope: string;
  publicSummary: string;
  entities: string[];
  topics: string[];
  reviewStatus: string;
};

export type Snapshot = {
  schemaVersion: string;
  dataMode: "OBSERVED";
  isRealCollection: true;
  observationDate: string;
  lastSuccessfulUpdate: string;
  activeSources: number;
  integratedSources: number;
  verifiedDocuments: number;
  window: { start: string; end: string; timezone: string; days: number };
  comparison: { status: "available" | "insufficient_data"; reason: string | null };
  regions: Record<Region, RegionalData>;
  sources: SourceStatus[];
  documents: Evidence[];
  reviewDocuments?: ReviewDocument[];
};

export type ObservatoryData = {
  metadata: Snapshot;
  regions: Record<Region, RegionalData>;
  documents: Evidence[];
  reviewDocuments: ReviewDocument[];
};

export type RegionalData = {
  region: Region;
  documents: number;
  minimumSample: number;
  comparisonMinimumSample: number;
  comparisonStatus: "available" | "insufficient_data";
  comparisonEvidence?: {
    sourceTypes: Partial<Record<SourceType, boolean>>;
    scope: "source_space_evidence";
  };
  comparisonReason?: string;
  keywords: Keyword[];
};

export type SnapshotHistory = {
  observationDate: string;
  lastSuccessfulUpdate: string;
  entityMatchedDocuments: number;
  entityAndTopicDocuments: Record<Region, number>;
  activeSources: number;
  comparisonStatus: "available" | "insufficient_data";
  sha256: string;
  url: string;
};

export type HistoryIndex = {
  trendStatus: "insufficient_data" | "multiple_observations_available";
  trendNote: string;
  snapshots: SnapshotHistory[];
};

export type WorkflowRecord = {
  runId: string;
  event: "schedule" | "workflow_dispatch";
  outcome: "success" | "failure" | "cancelled";
  runStartedAt: string;
  runUrl: string;
  observationDate: string;
  publicationStatus: string;
  scheduleEvidence: string;
};

export type WorkflowIndex = {
  status: string;
  scheduleStatus: string;
  successfulScheduleStatus: string;
  records: WorkflowRecord[];
};

export const sourceTypeLabels: Record<SourceType, string> = {
  social: "Social",
  media: "Media",
  official: "Official",
  community: "Community",
};

export const sourceTypeChinese: Record<SourceType, string> = {
  social: "社交讨论",
  media: "媒体报道",
  official: "官方发布",
  community: "开发者社区",
};
