export async function api(path, body) {
  let response
  try {
    response = await fetch(`/api${path}`, body && {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    throw new Error('Cannot reach the PreFlight server.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    throw new Error(data?.error?.message ?? `The server is not responding (${response.status}).`)
  }
  return data
}
