import { apiFetch } from "./_product/client";
export default async function Page() {
  const base = process.env.NEXT_PUBLIC_API || '/backend';
  let health: any = null;
  try { const r = await apiFetch(`${base}/healthz`, { cache: 'no-store' }); health = await r.json(); } catch { health = { error: 'api offline — start services/api on :8090' }; }
  return (<main><h1>Forge — Project dashboard</h1><p>Human-gated agent runs: intake → plan → approve → run → review → merge.</p><pre>{JSON.stringify(health, null, 2)}</pre></main>);
}
