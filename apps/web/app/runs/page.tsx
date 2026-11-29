"use client";
import { useState } from "react";
const base = process.env.NEXT_PUBLIC_API || "http://localhost:8090";
export default function Runs() {
  const [rid, setRid] = useState(""); const [out, setOut] = useState<any>(null);
  async function load() { const r = await fetch(`${base}/runs/${rid}`); setOut(await r.json()); }
  async function events() { const r = await fetch(`${base}/runs/${rid}/events`); setOut(await r.json()); }
  return (<main><h1>Runs</h1><label htmlFor="rid">Run ID</label>
    <input id="rid" value={rid} onChange={e => setRid(e.target.value)} style={{ display: 'block', width: 400 }} />
    <div><button onClick={load}>Status</button> <button onClick={events}>Events + checkpoint</button></div>
    <pre tabIndex={0}>{JSON.stringify(out, null, 2)}</pre></main>);
}
