"use client";
import { apiFetch } from "../_product/client";
import { useState } from "react";
const base = process.env.NEXT_PUBLIC_API || "/backend";
export default function Review() {
  const [cs, setCs] = useState(""); const [out, setOut] = useState<any>(null);
  async function load() { const r = await apiFetch(`${base}/changesets/${cs}`); setOut(await r.json()); }
  return (<main><h1>Review</h1><label htmlFor="cs">Changeset ID</label>
    <input id="cs" value={cs} onChange={e => setCs(e.target.value)} style={{ display: 'block', width: 400 }} />
    <button onClick={load}>Diff</button><pre tabIndex={0}>{JSON.stringify(out, null, 2)}</pre>
    <p>Approval requires manage scope + passing tests; conflicts pause the run.</p></main>);
}
