import { API } from './site';
export class ApiError extends Error { status: number; issues?: { path: string; message: string }[]; constructor(status: number, m: string, issues?: any) { super(m); this.status = status; this.issues = issues; } }
export async function api<T = any>(path: string, method = 'GET', body?: unknown): Promise<T> {
  let r: Response; try { r = await fetch(API + path, { method, credentials: 'include', headers: body ? { 'content-type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined }); } catch { throw new ApiError(0, 'The ChaosFactory server is not answering. Check that it is running.'); }
  if (r.status === 204) return undefined as T; const j = await r.json().catch(() => ({})); if (!r.ok) { const d = j.detail; throw new ApiError(r.status, typeof d === 'string' ? d : d?.message || 'Something went wrong.', j.issues || d?.issues); } return j;
}
export interface Me { id: string; email: string; name: string; role: string; tier: string; limits: { renders_per_day: number; max_seconds: number; qualities: string[] } }
export interface Job { id: string; episode: string; state: string; progress: number; error: string | null; title?: string; quality?: string; created: string }
export const DONE = ['COMPLETED', 'FAILED', 'CANCELLED', 'WAITING_FOR_REVIEW'];
export const STATE: Record<string, string> = { CREATED: 'Received', VALIDATING: 'Checking', QUEUED: 'Waiting for a renderer', PREPARING: 'Preparing', ANIMATING: 'Animating', RENDERING: 'Rendering', ENCODING: 'Encoding', VERIFYING: 'Checking the video', COMPLETED: 'Done', FAILED: 'Failed', CANCELLED: 'Cancelled', RETRYING: 'Trying again', WAITING_FOR_REVIEW: 'Waiting for review' };
