export interface HealthResponse {
  status: string
  version: string
}

export async function getHealth(): Promise<HealthResponse> {
  const baseUrl = (import.meta.env.VITE_API_URL || '/api').replace(/\/+$/, '')
  const response = await fetch(`${baseUrl}/v1/health`)
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`)
  }
  return (await response.json()) as HealthResponse
}
