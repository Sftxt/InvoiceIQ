const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim()

export function apiUrl(path: string): string {
  if (!configuredBaseUrl) return path
  return `${configuredBaseUrl.replace(/\/+$/, '')}${path.startsWith('/') ? path : `/${path}`}`
}
