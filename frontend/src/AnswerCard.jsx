import { useState } from 'react'

const CONFIDENCE = { high: 'text-emerald-300', medium: 'text-amber-300', low: 'text-rose-300' }

const day = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })

function Heading({ children }) {
  return <h3 className="mt-5 mb-1 text-sm font-bold tracking-widest text-electric uppercase">{children}</h3>
}

function Evidence({ incident }) {
  return (
    <li className="rounded border border-line p-3">
      <p className="font-bold">
        {incident.id} <span className="font-normal text-muted">{day(incident.date)} · {incident.service}</span>
      </p>
      {incident.root_cause && <p className="text-muted">{incident.root_cause}</p>}
      {incident.fixes_tried.map((attempt, i) => (
        <p key={i} className={attempt.result === 'worked' ? 'text-emerald-300' : 'text-rose-300'}>
          {attempt.result === 'worked' ? '✓ worked: ' : '✗ failed: '}
          {attempt.fix}
        </p>
      ))}
    </li>
  )
}

function Outcome({ answer, onOutcome }) {
  const [failing, setFailing] = useState(false)
  const [actualFix, setActualFix] = useState('')
  const [notes, setNotes] = useState('')
  const [state, setState] = useState({})

  async function send(worked) {
    setState({ busy: true })
    try {
      const data = await onOutcome({
        diagnosis_id: answer.diagnosis_id,
        worked,
        actual_fix: actualFix || null,
        notes: notes || null,
      })
      setState({ saved: data.incident.id })
    } catch (error) {
      setState({ error: error.message })
    }
  }

  if (state.saved) {
    return (
      <p role="status" className="mt-5 rounded border border-electric p-3">
        Remembered as <b>{state.saved}</b>. Diagnose again to see the difference.
      </p>
    )
  }
  // after a fallback there is no suggestion to rate, only a real fix to record
  const needsFix = answer.fallback && !actualFix.trim()
  return (
    <div className="mt-5 space-y-3">
      <div className="flex gap-3">
        <button className="bg-emerald-500 text-navy" disabled={state.busy || needsFix} onClick={() => send(true)}>
          It worked
        </button>
        <button className="border border-rose-400 text-rose-300" disabled={state.busy} onClick={() => setFailing(true)}>
          It failed
        </button>
      </div>
      {(failing || answer.fallback) && (
        <div className="space-y-2">
          <label className="block">
            What actually fixed it?
            <input value={actualFix} onChange={(e) => setActualFix(e.target.value)} placeholder="leave empty if unsolved" />
          </label>
          <label className="block">
            Notes
            <input value={notes} onChange={(e) => setNotes(e.target.value)} />
          </label>
          {!answer.fallback && (
            <button className="bg-electric text-navy" disabled={state.busy} onClick={() => send(false)}>
              Save failure
            </button>
          )}
        </div>
      )}
      {state.busy && <p role="status" className="animate-pulse text-muted">Retaining in memory…</p>}
      {state.error && <p role="alert" className="text-rose-300">{state.error}</p>}
    </div>
  )
}

export default function AnswerCard({ title, answer, onOutcome }) {
  return (
    <article className="rounded-lg border border-line bg-panel p-5 wrap-anywhere">
      <header className="flex flex-wrap justify-between gap-2">
        <h2 className="font-bold text-muted uppercase">{title}</h2>
        <span className={`font-bold ${CONFIDENCE[answer.confidence]}`}>{answer.confidence} confidence</span>
      </header>
      {answer.notice && <p className="mt-3 rounded border border-amber-400 p-2 text-amber-200">{answer.notice}</p>}

      <Heading>Likely cause</Heading>
      <p className="text-xl">{answer.likely_cause}</p>
      <Heading>Next step</Heading>
      <p className="text-xl font-bold">{answer.next_step}</p>

      {answer.avoid.length > 0 && (
        <div className="mt-5 rounded border-2 border-rose-400 bg-rose-950/40 p-3">
          <h3 className="font-bold tracking-widest text-rose-300 uppercase">Don’t try this</h3>
          {answer.avoid.map((item, i) => (
            <p key={i} className="mt-1">
              <b>{item.fix}</b> — {item.reason} <span className="text-muted">({item.incident_id})</span>
            </p>
          ))}
        </div>
      )}

      {answer.reflection && (
        <>
          <Heading>What memory says</Heading>
          <p className="text-muted">{answer.reflection}</p>
        </>
      )}

      <Heading>Evidence</Heading>
      {answer.incidents.length === 0 ? (
        <p className="text-muted">{answer.used_memory ? 'No past incident cited.' : 'No memory used.'}</p>
      ) : (
        <ul className="space-y-2">
          {answer.incidents.map((incident) => <Evidence key={incident.id} incident={incident} />)}
        </ul>
      )}
      {onOutcome && <Outcome answer={answer} onOutcome={onOutcome} />}
    </article>
  )
}
