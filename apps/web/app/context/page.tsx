"use client";
import { apiFetch } from "../_product/client";
import { useState } from "react";
const base = process.env.NEXT_PUBLIC_API || "/backend";
export default function Context() {
  const [pid, setPid] = useState(""); const [q, setQ] = useState("add");
  const [out, setOut] = useState<any>(null);
  async function search() {
    const r = await apiFetch(`${base}/context/search`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project_id: pid, q }) });
    setOut(await r.json());
  }
  return (<main><h1>Context</h1><p>Syntax-aware chunks with commit provenance. Secrets excluded at index time.</p>
    <label htmlFor="pid">Project ID</label>
    <input id="pid" value={pid} onChange={e => setPid(e.target.value)} style={{ display: 'block', width: 400 }} />
    <label htmlFor="q">Query</label>
    <input id="q" value={q} onChange={e => setQ(e.target.value)} style={{ display: 'block', width: 400 }} />
    <button onClick={search}>Search</button>
    <pre tabIndex={0}>{JSON.stringify(out, null, 2)}</pre></main>);
}
