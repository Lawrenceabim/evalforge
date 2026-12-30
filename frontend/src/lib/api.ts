type Problem = { title?: string; detail?: string; errors?: { msg: string }[] };

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/**
 * True when the server didn't answer at all, as opposed to answering with an error. On free
 * hosting that usually means it is asleep and will be back within a minute.
 */
export function isUnreachable(error: unknown): boolean {
  return !(error instanceof ApiError) || error.status >= 502;
}

/** Retry settings for the first requests of a visit: every 3 seconds, for about a minute. */
export const WHILE_WAKING = {
  retry: (failures: number, error: Error) => failures < 20 && isUnreachable(error),
  retryDelay: 3000,
};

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
