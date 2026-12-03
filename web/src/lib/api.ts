export interface ErrorField {
  message: string;
  field: string;
}

export class ApiError extends Error {
  field: string;
  status: number;
  constructor(message: string, field = 'genel', status = 0) {
    super(message);
    this.name = 'ApiError';
    this.field = field;
    this.status = status;
  }
}

export type Mode = 'stress_strain' | 'force_extension';

export interface LoadInfo {
  file_id: string;
  name: string;
  rows: number;
  columns: string[];
  guess: [number, number];
  mode_guess: Mode;
  is_sample: boolean;
  defaults: { A0: number | null; L0: number | null };
}

/** Same field names as the server's AnalyzeIn model. */
export interface AnalyzeReq {
  file_id: string;
  mode: Mode;
  x_col: string;
  y_col: string;
  A0: number | null;
  L0: number | null;
  nu: number;
  z_pct: number | null;
  alpha: number | null;
  range: [number, number] | null;
}

export interface Note {
  text: string;
  kind: 'bilgi' | 'uyarı';
  area: 'genel' | 'uzatma';
}

/** Shape of server/serialize.py analysis_json; chart parts are typed loosely until the chart tasks. */
export interface AnalyzeResult {
  results: {
    E: number | null; r2: number | null; rp02: number | null; uts: number | null;
    ag: number | null; af: number | null; n: number | null;
    upper_yield: number | null; lower_yield: number | null;
  };
  brittle: boolean;
  auto_range: [number, number];
  stress_max: number;
  charts: Record<string, any>;
  table: { eps: number; sigma: number; source: string }[];
  notes: Note[];
}

async function parse<T>(res: Response): Promise<T> {
  if (res.ok) return (await res.json()) as T;
  throw await toError(res);
}

async function toError(res: Response): Promise<ApiError> {
  try {
    const body = await res.json();
    const e = body?.error;
    if (e && typeof e.message === 'string') return new ApiError(e.message, e.field ?? 'genel', res.status);
  } catch {
    /* fall through */
  }
  return new ApiError(`Sunucu hatası (${res.status}).`, 'genel', res.status);
}

async function send(url: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch {
    throw new ApiError('Sunucuya ulaşılamadı.', 'genel', 0);
  }
}

const json = (req: AnalyzeReq): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(req),
});

export async function load(file: File): Promise<LoadInfo> {
  const form = new FormData();
  form.append('file', file, file.name);
  return parse<LoadInfo>(await send('/api/load', { method: 'POST', body: form }));
}

export async function sample(): Promise<LoadInfo> {
  return parse<LoadInfo>(await send('/api/sample', { method: 'POST' }));
}

export async function analyze(req: AnalyzeReq): Promise<AnalyzeResult> {
  return parse<AnalyzeResult>(await send('/api/analyze', json(req)));
}

export async function exportCsv(req: AnalyzeReq): Promise<Blob> {
  const res = await send('/api/export/csv', json(req));
  if (!res.ok) throw await toError(res);
  return res.blob();
}

export async function exportApdl(req: AnalyzeReq): Promise<string> {
  const body = await parse<{ text: string }>(await send('/api/export/apdl', json(req)));
  return body.text;
}
