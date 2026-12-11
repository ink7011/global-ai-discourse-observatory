import type { ObservatoryData, Snapshot } from "./types.ts";
import observedSnapshot from "../public/data/latest.json";

/**
 * Server-side data boundary: only validated OBSERVED snapshots enter this module.
 * DEMO fixtures remain separately importable for isolated tests and Storybook-style demos.
 */
export function getObservatoryData(): ObservatoryData {
  const snapshot = observedSnapshot as unknown as Snapshot;
  if (snapshot.dataMode !== "OBSERVED" || !snapshot.isRealCollection || !snapshot.regions) {
    throw new Error("No validated observed snapshot is available. Refusing to substitute DEMO data.");
  }
  return {
    metadata: snapshot,
    documents: snapshot.documents,
    // Complete entity-matched review ledger; a different, wider metric than the
    // entity-and-topic documents shown in the regional topic views.
    reviewDocuments: snapshot.reviewDocuments ?? [],
    regions: Object.fromEntries(Object.entries(snapshot.regions).map(([id, region]) => [id, {
      ...region,
      // Older published history predates this composition guard and remains unchanged.
      comparisonStatus: region.comparisonStatus ?? "insufficient_data",
    }])) as ObservatoryData["regions"],
  };
}
