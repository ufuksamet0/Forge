"use client";
import { apiFetch } from "../_product/client";
import { useState } from "react";
const base = process.env.NEXT_PUBLIC_API || "/backend";
export default function Tests() {
  const [tid, setTid] = useState(""); const [out, setOut] = useState<any>(null);
  async function load() { const r = await apiFetch(`${base}/tests/runs/${tid}`); setOut(await r.json()); }
  return (<main><h1>Tests</h1><label htmlFor="tid">Test run ID</label>
    <input id="tid" value={tid} onChange={e => setTid(e.target.value)} style={{ display: 'block', width: 400 }} />
    <button onClick={load}>Failures + artifacts</button><pre tabIndex={0}>{JSON.stringify(out, null, 2)}</pre></main>);
}
