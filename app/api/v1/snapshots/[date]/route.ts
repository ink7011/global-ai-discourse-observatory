import { NextResponse } from "next/server";
import history from "../../../../../public/data/history.json";

export async function GET(request: Request, { params }: { params: Promise<{ date: string }> }) {
  const { date } = await params;
  const entry = history.snapshots.find((snapshot) => snapshot.observationDate === date);
  if (!entry) return NextResponse.json({ error: "No formally published snapshot for this date" }, { status: 404 });
  const response = await fetch(new URL(`/data/snapshots/${date}.json`, request.url));
  if (!response.ok) return NextResponse.json({ error: "Published snapshot copy is unavailable" }, { status: 503 });
  const contents = await response.text();
  return new Response(contents, {
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Content-Disposition": `attachment; filename="observed-snapshot-${date}.json"`,
      "Cache-Control": "public, max-age=31536000, immutable",
      "X-Content-SHA256": entry.sha256,
    },
  });
}
