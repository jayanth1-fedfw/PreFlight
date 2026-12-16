export async function api(path, body) {
  let response
  try {
    response = await fetch(`/api${path}`, {
      // never spin forever; saving an outcome is the slowest call
      signal: AbortSignal.timeout(120000),
      ...(body && {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      }),
    })
  } catch (error) {
    throw new Error(error.name === 'TimeoutError' ? 'The server took too long to answer.' : 'Cannot reach the PreFlight server.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    throw new Error(data?.error?.message ?? `The server is not responding (${response.status}).`)
  }
  return data
}
