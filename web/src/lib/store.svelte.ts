import * as api from './api';
import type { AnalyzeReq, AnalyzeResult, ErrorField, LoadInfo, Mode } from './api';

export const DEBOUNCE_MS = 250;

export interface Inputs {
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

type InputKey = keyof Inputs;
/** Changing these makes the old E range meaningless, so it returns to auto. */
const RANGE_RESET: InputKey[] = ['mode', 'x_col', 'y_col', 'A0', 'L0'];

const defaultInputs = (): Inputs => ({
  mode: 'stress_strain', x_col: '', y_col: '', A0: null, L0: null,
  nu: 0.3, z_pct: null, alpha: null, range: null,
});

function toError(e: unknown): ErrorField {
  if (e instanceof api.ApiError) return { message: e.message, field: e.field };
  return { message: e instanceof Error ? e.message : 'Beklenmeyen hata.', field: 'genel' };
}

export class AppState {
  file = $state<LoadInfo | null>(null);
  inputs = $state<Inputs>(defaultInputs());
  result = $state<AnalyzeResult | null>(null);
  error = $state<ErrorField | null>(null);
  busy = $state(false);
  /** An input changed and the recalculation has not finished yet: results are shown dimmed. */
  pending = $state(false);
  seq = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;

  request(): AnalyzeReq | null {
    if (!this.file) return null;
    const i = this.inputs;
    return {
      file_id: this.file.file_id,
      mode: i.mode, x_col: i.x_col, y_col: i.y_col,
      A0: i.mode === 'force_extension' ? i.A0 : null,
      L0: i.mode === 'force_extension' ? i.L0 : null,
      nu: i.nu, z_pct: i.z_pct, alpha: i.alpha, range: i.range ? [...i.range] : null,
    };
  }

  setInput<K extends InputKey>(key: K, value: Inputs[K]) {
    this.inputs[key] = value;
    if (RANGE_RESET.includes(key)) this.inputs.range = null;
    if (!this.file) return;
    this.pending = true;
    this.clearTimer();
    this.timer = setTimeout(() => {
      this.timer = null;
      void this.runAnalyze();
    }, DEBOUNCE_MS);
  }

  async runAnalyze(): Promise<void> {
    this.clearTimer();
    const req = this.request();
    if (!req) return;
    const mine = ++this.seq;
    this.busy = true;
    this.pending = true;
    try {
      const r = await api.analyze(req);
      if (mine !== this.seq) return;
      this.result = r;
      this.error = null;
    } catch (e) {
      if (mine !== this.seq) return;
      this.error = toError(e); // previous result stays
    }
    if (mine === this.seq) {
      this.busy = false;
      this.pending = this.timer !== null;
    }
  }

  async loadFile(f: File): Promise<void> {
    await this.adopt(() => api.load(f));
  }

  async loadSample(): Promise<void> {
    await this.adopt(() => api.sample());
  }

  private loadSeq = 0;

  private async adopt(fetchInfo: () => Promise<LoadInfo>): Promise<void> {
    const mineLoad = ++this.loadSeq;
    const empty = !this.file;
    if (empty) this.busy = true;
    let info: LoadInfo;
    try {
      info = await fetchInfo();
    } catch (e) {
      if (mineLoad !== this.loadSeq) return;
      // A failed load changes nothing: previous file, inputs, result and timers stay as they were.
      this.error = toError(e);
      if (empty) this.busy = false;
      return;
    }
    if (mineLoad !== this.loadSeq) return;
    this.clearTimer();
    this.seq++; // drops any in-flight analyze of the previous file
    const [xi, yi] = info.guess;
    this.file = info;
    this.result = null;
    this.error = null;
    this.inputs = {
      ...defaultInputs(),
      mode: info.mode_guess,
      x_col: info.columns[xi] ?? '',
      y_col: info.columns[yi] ?? '',
      A0: info.defaults.A0,
      L0: info.defaults.L0,
    };
    await this.runAnalyze();
  }

  reset() {
    this.clearTimer();
    this.seq++;
    this.loadSeq++;
    this.file = null;
    this.result = null;
    this.error = null;
    this.busy = false;
    this.pending = false;
    this.inputs = defaultInputs();
  }

  private clearTimer() {
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
  }
}

export const app = new AppState();
