import { useCallback, useEffect, useState } from 'react'
import AnswerCard from './AnswerCard.jsx'
import { api } from './api.js'
import Preflight from './Preflight.jsx'
import { SAMPLES } from './samples.js'
import Timeline from './Timeline.jsx'

export default function App() {
  const [log, setLog] = useState('')
  const [service, setService] = useState('')
  const [useMemory, setUseMemory] = useState(true)
  const [answers, setAnswers] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [events, setEvents] = useState(null)
  const [timelineError, setTimelineError] = useState('')

  const loadTimeline = useCallback(async () => {
    try {
      setEvents((await api('/timeline')).events)
      setTimelineError('')
    } catch (e) {
      setTimelineError(e.message)
    }
  }, [])
  useEffect(() => { loadTimeline() }, [loadTimeline])

  async function run(modes) {
    setLoading(true)
    setError('')
    setAnswers([])
    try {
      const body = (use_memory) => ({ log, service: service || null, use_memory })
      // keep the answer that arrived if the other one in Compare failed
      const settled = await Promise.allSettled(modes.map((mode) => api('/diagnose', body(mode))))
      setAnswers(settled.filter((s) => s.status === 'fulfilled').map((s) => s.value))
      setError(settled.find((s) => s.status === 'rejected')?.reason.message ?? '')
    } finally {
      setLoading(false)
    }
  }

  async function sendOutcome(body) {
    try {
      return await api('/outcome', body)
    } finally {
      loadTimeline() // a failed retain is listed too
    }
  }

  const empty = !log.trim()
  return (
    <main className="mx-auto max-w-[120rem] p-6">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">
          Pre<span className="text-electric">Flight</span>
          <span className="ml-4 text-base font-normal text-muted">the deploy agent that remembers what didn’t work</span>
        </h1>
        <button
          role="switch"
          aria-checked={useMemory}
          disabled={loading}
          onClick={() => setUseMemory(!useMemory)}
          className={useMemory ? 'bg-electric text-navy' : 'border border-line text-muted'}
        >
          Memory {useMemory ? 'ON' : 'OFF'}
        </button>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <div className="space-y-6">
          <section className="space-y-3 rounded-lg border border-line bg-panel p-5">
            <div className="flex flex-wrap gap-2">
              {SAMPLES.map((sample) => (
                <button
                  key={sample.name}
                  disabled={loading}
                  className="border border-line text-muted hover:border-electric"
                  onClick={() => { setLog(sample.log); setService(sample.service); setAnswers([]); setError('') }}
                >
                  {sample.name}
                </button>
              ))}
            </div>
            <label className="block">
              Failing log
              <textarea rows={11} maxLength={20000} value={log} onChange={(e) => setLog(e.target.value)} placeholder="Paste a failing build or deploy log" />
            </label>
            <label className="block">
              Service
              <select value={service} onChange={(e) => setService(e.target.value)}>
                <option value="">not sure</option>
                {['api-gateway', 'orders-api', 'web', 'postgres'].map((name) => <option key={name}>{name}</option>)}
              </select>
            </label>
            <div className="flex gap-3">
              <button className="bg-electric text-navy" disabled={empty || loading} onClick={() => run([useMemory])}>Diagnose</button>
              <button className="border border-electric text-electric" disabled={empty || loading} onClick={() => run([false, true])}>Compare</button>
            </div>
          </section>
          <Preflight useMemory={useMemory} />
          <Timeline events={events} error={timelineError} />
        </div>

        <section aria-live="polite">
          {loading && <p className="animate-pulse rounded-lg border border-electric p-6 text-xl">Searching past failures…</p>}
          {error && <p role="alert" className="rounded-lg border border-rose-400 p-6 text-rose-300">{error}</p>}
          {!loading && !error && answers.length === 0 && (
            <p className="rounded-lg border border-dashed border-line p-10 text-center text-muted">
              Pick a sample or paste a log, then press Diagnose.
            </p>
          )}
          <div className={`grid items-start gap-4 ${answers.length > 1 ? 'xl:grid-cols-2' : ''}`}>
            {answers.map((answer) => {
              // in Compare, only the memory answer is rated
              const rateable = answers.length === 1 || answer.used_memory
              return (
                <AnswerCard
                  key={answer.diagnosis_id}
                  title={answer.used_memory ? 'With memory' : 'Without memory'}
                  answer={answer}
                  onOutcome={rateable ? sendOutcome : null}
                />
              )
            })}
          </div>
        </section>
      </div>
    </main>
  )
}
