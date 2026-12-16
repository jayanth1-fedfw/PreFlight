import { useState } from 'react'
import { api } from './api.js'

export default function Preflight({ useMemory }) {
  const [change, setChange] = useState('')
  const [state, setState] = useState({})

  async function check() {
    setState({ busy: true })
    try {
      setState({ result: await api('/preflight', { change_description: change }) })
    } catch (error) {
      setState({ error: error.message })
    }
  }

  return (
    <section className="space-y-3 rounded-lg border border-line bg-panel p-5 wrap-anywhere">
      <h2 className="font-bold text-muted uppercase">Preflight check</h2>
      <label className="block">
        What are you about to deploy?
        <textarea rows={2} maxLength={4000} value={change} onChange={(e) => setChange(e.target.value)} placeholder="Moving orders-api from Render to Kubernetes" />
      </label>
      <button className="border border-electric text-electric" disabled={!useMemory || !change.trim() || state.busy} onClick={check}>
        Check before deploying
      </button>
      {!useMemory && <p className="text-muted">Turn memory on: warnings come only from past incidents.</p>}
      {state.busy && <p role="status" className="animate-pulse text-muted">Checking past incidents…</p>}
      {state.error && <p role="alert" className="text-rose-300">{state.error}</p>}
      {useMemory && state.result?.notice && <p className="text-amber-200">{state.result.notice}</p>}
      {useMemory && state.result?.warnings.map((w) => (
        <div key={w.incident_id} className="rounded border border-amber-400 p-3">
          <p className="font-bold text-amber-200">{w.incident_id} <span className="font-normal text-muted">{w.date} · {w.service}</span></p>
          <p>{w.what_broke}</p>
          <p className="font-bold">Check: {w.check}</p>
          {w.fixed_by && <p className="text-emerald-300">✓ fixed last time by: {w.fixed_by}</p>}
        </div>
      ))}
    </section>
  )
}
