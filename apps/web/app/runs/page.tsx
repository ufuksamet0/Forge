"use client";
import { apiFetch } from "../_product/client";
import { useState } from "react";
const base = process.env.NEXT_PUBLIC_API || "/backend";
export default function Runs() {
  const [rid, setRid] = useState(""); const [out, setOut] = useState<any>(null);
  async function load() { const r = await apiFetch(`${base}/runs/${rid}`); setOut(await r.json()); }
  async function events() { const r = await apiFetch(`${base}/runs/${rid}/events`); setOut(await r.json()); }
  return (<main><h1>Runs</h1><label htmlFor="rid">Run ID</label>
    <input id="rid" value={rid} onChange={e => setRid(e.target.value)} style={{ display: 'block', width: 400 }} />
    <div><button onClick={load}>Status</button> <button onClick={events}>Events + checkpoint</button></div>
    <pre tabIndex={0}>{JSON.stringify(out, null, 2)}</pre></main>);
}
