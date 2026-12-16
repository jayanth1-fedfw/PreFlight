export default function Timeline({ events, error }) {
  return (
    <section className="rounded-lg border border-line bg-panel p-5 wrap-anywhere">
      <h2 className="font-bold text-muted uppercase">What the agent learned</h2>
      {error && <p role="alert" className="mt-2 text-rose-300">{error}</p>}
      {!events && !error && <p className="mt-2 animate-pulse text-muted">Loading…</p>}
      {events?.length === 0 && <p className="mt-2 text-muted">Nothing yet. Rate a suggestion and it shows up here.</p>}
      <ol className="mt-3 space-y-3 border-l-2 border-electric pl-4">
        {events?.map((event) => (
          <li key={`${event.incident_id}-${event.at}-${event.suggested}`}>
            <p className="text-muted">
              {new Date(event.at).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })} ·{' '}
              <b className="text-slate-100">{event.incident_id}</b> · {event.service}
            </p>
            {event.suggested && (
              <p className={event.worked ? 'text-emerald-300' : 'text-rose-300'}>
                {event.worked ? '✓ worked: ' : '✗ failed: '}
                {event.suggested}
              </p>
            )}
            {event.actual_fix && <p className="text-emerald-300">✓ real fix: {event.actual_fix}</p>}
            {event.notes && <p className="text-muted">{event.notes}</p>}
            {!event.retained && <p className="text-amber-300">Not yet retained by Hindsight.</p>}
          </li>
        ))}
      </ol>
    </section>
  )
}
