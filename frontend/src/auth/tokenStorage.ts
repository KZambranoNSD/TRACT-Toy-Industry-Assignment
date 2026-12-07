// The login token lives in sessionStorage: it survives a refresh and is
// cleared when the tab closes (specs/2026-12-07-toy-list).
const KEY = 'tract.token'

export function getToken(): string | null {
  return sessionStorage.getItem(KEY)
}

export function setToken(token: string): void {
  sessionStorage.setItem(KEY, token)
}

export function clearToken(): void {
  sessionStorage.removeItem(KEY)
}
