type Problem = { title?: string; detail?: string; errors?: { msg: string }[] };

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`/api${path}`, { ...init, headers });

  if (!response.ok) {
    const problem = (await response.json().catch(() => null)) as Problem | null;
    const message =
      problem?.errors?.[0]?.msg ?? problem?.detail ?? problem?.title ?? response.statusText;
    throw new ApiError(response.status, message);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}
