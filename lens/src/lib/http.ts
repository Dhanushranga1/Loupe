// Base address of the Loupe server and the shared JSON GET helper.

export const BASE_URL = import.meta.env.VITE_LOUPE_SERVER_URL ?? "http://127.0.0.1:8765";

export async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(`${path} -> HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}
