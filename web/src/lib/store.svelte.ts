import * as api from './api';
import type { AnalyzeResult, ErrorField, LoadInfo, Member, Mode, Req } from './api';

export const DEBOUNCE_MS = 250;
export const MAX_FILES = 30;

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
  /** Continues the curve when the extensometer (x_col) stops mid-test; null: none. */
  x2_col: string | null;
}

/** Inputs that belong to one specimen; nu, z_pct and alpha are shared by all of them. */
type OwnInputs = Pick<Inputs, 'mode' | 'x_col' | 'y_col' | 'A0' | 'L0' | 'range' | 'x2_col'>;

export interface Specimen {
  info: LoadInfo;
  own: OwnInputs;
  included: boolean;
}

/** `view` value for the average of all included specimens. */
export const AVERAGE = -1;

type InputKey = keyof Inputs;
/** Changing these makes the old E range meaningless, so it returns to auto. */
const RANGE_RESET: InputKey[] = ['mode', 'x_col', 'y_col', 'A0', 'L0', 'x2_col'];

const defaultInputs = (): Inputs => ({
  mode: 'stress_strain', x_col: '', y_col: '', A0: null, L0: null,
  nu: 0.3, z_pct: null, alpha: null, range: null, x2_col: null,
});

function ownInputs(info: LoadInfo): OwnInputs {
  const [xi, yi] = info.guess;
  return {
    mode: info.mode_guess,
    x_col: info.columns[xi] ?? '',
    y_col: info.columns[yi] ?? '',
    A0: info.defaults.A0,
    L0: info.defaults.L0,
    range: null,
    x2_col: info.guess_x2 === null || info.guess_x2 === undefined ? null : info.columns[info.guess_x2] ?? null,
  };
}

/** One loaded file as its specimens: itself first, then any others written into the same file. */
const specimensOf = (info: LoadInfo): LoadInfo[] => [info, ...(info.more ?? [])];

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
  /** Filled only when several files were loaded together; `file` and `inputs` then follow `view`. */
  specimens = $state<Specimen[]>([]);
  members = $state<Member[]>([]);
  view = $state(AVERAGE);
  /** Files left out of the last load because they could not be read. */
  skipped = $state<string | null>(null);
  seq = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;

  get multi(): boolean { return this.specimens.length > 1; }
  get isAverage(): boolean { return this.multi && this.view === AVERAGE; }

  request(): Req | null {
    if (!this.file) return null;
    const i = this.inputs;
    if (this.isAverage) {
      return {
        specimens: this.specimens.map(({ info, own, included }) => ({
          file_id: info.file_id, mode: own.mode, x_col: own.x_col, y_col: own.y_col,
          A0: own.mode === 'force_extension' ? own.A0 : null,
          L0: own.mode === 'force_extension' ? own.L0 : null,
          range: own.range ? [...own.range] : null, included, x2_col: own.x2_col,
        })),
        nu: i.nu, z_pct: i.z_pct, alpha: i.alpha,
      };
    }
    return {
      file_id: this.file.file_id,
      mode: i.mode, x_col: i.x_col, y_col: i.y_col,
      A0: i.mode === 'force_extension' ? i.A0 : null,
      L0: i.mode === 'force_extension' ? i.L0 : null,
      nu: i.nu, z_pct: i.z_pct, alpha: i.alpha, range: i.range ? [...i.range] : null, x2_col: i.x2_col,
    };
  }

  setInput<K extends InputKey>(key: K, value: Inputs[K]) {
    this.inputs[key] = value;
    if (RANGE_RESET.includes(key)) this.inputs.range = null;
    this.storeOwn(key, value);
    if (!this.file) return;
    this.pending = true;
    this.clearTimer();
    this.timer = setTimeout(() => {
      this.timer = null;
      void this.runAnalyze();
    }, DEBOUNCE_MS);
  }

  /** Keeps a specimen's own inputs; changed on the average screen, they apply to every specimen. */
  private storeOwn(key: InputKey, value: unknown) {
    if (!this.multi) return;
    for (const s of this.isAverage ? this.specimens : [this.specimens[this.view]]) {
      if (!(key in s.own)) return;
      if ((key === 'x_col' || key === 'y_col' || (key === 'x2_col' && value !== null))
        && !s.info.columns.includes(value as string)) continue;
      (s.own as Record<string, unknown>)[key] = value;
      if (RANGE_RESET.includes(key)) s.own.range = null;
    }
  }

  /** Puts the shown specimen (or the values common to all) into `file` and `inputs`. */
  private syncInputs() {
    const s = this.specimens[Math.max(this.view, 0)];
    const own: OwnInputs = { ...s.own, range: s.own.range ? [...s.own.range] : null };
    if (this.isAverage) {
      own.range = null;
      for (const k of ['A0', 'L0', 'x2_col'] as const) {
        if (this.specimens.some((o) => o.own[k] !== own[k])) own[k] = null;
      }
    }
    this.file = s.info;
    this.inputs = { ...this.inputs, ...own };
  }

  /** Shows one specimen, or the average with AVERAGE. */
  async show(view: number): Promise<void> {
    if (!this.multi || view === this.view) return;
    this.view = view;
    this.result = null; // never show one specimen's numbers under another one's name
    this.error = null;
    this.syncInputs();
    await this.runAnalyze();
  }

  async toggle(i: number): Promise<void> {
    const s = this.specimens[i];
    if (s.included && this.specimens.filter((o) => o.included).length === 1) return;
    s.included = !s.included;
    if (this.isAverage) await this.runAnalyze();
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
      if (r.members) this.members = r.members;
      else if (this.multi && this.members[this.view]) {
        this.members[this.view] = { E: r.results.E, uts: r.results.uts, error: null,
          warn: r.notes.some((n) => n.kind === 'uyarı' && n.area === 'genel') };
      }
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
    await this.adopt(async () => specimensOf(await api.load(f)));
  }

  /** Several files together are repeated tests of one material: the average is shown first. */
  async loadFiles(files: File[]): Promise<void> {
    if (files.length === 0) return;
    if (files.length === 1) return this.loadFile(files[0]);
    if (files.length > MAX_FILES) {
      this.error = { message: `En fazla ${MAX_FILES} dosya birlikte yüklenebilir.`, field: 'file' };
      return;
    }
    const sorted = [...files].sort((a, b) => a.name.localeCompare(b.name, 'tr', { numeric: true }));
    let bad: string[] = [];
    const ok = await this.adopt(async () => {
      const done = await Promise.allSettled(sorted.map((f) => api.load(f)));
      const infos = done.flatMap((d) => (d.status === 'fulfilled' ? specimensOf(d.value) : []));
      if (!infos.length) throw (done[0] as PromiseRejectedResult).reason;
      bad = sorted.filter((_, i) => done[i].status === 'rejected').map((f) => f.name);
      return infos;
    });
    if (ok && bad.length) this.skipped = `Okunamadı: ${bad.join(', ')}`;
  }

  async loadSample(): Promise<void> {
    await this.adopt(async () => [await api.sample()]);
  }

  /**
   * Adds files to what is open: one open file becomes the first specimen of a group.
   * New specimens copy the mode, columns, A0 and L0 that every current specimen shares.
   */
  async addFiles(files: File[]): Promise<void> {
    if (!this.file || !files.length) return;
    const i = this.inputs;
    const base: Specimen[] = this.multi ? this.specimens : [{
      info: this.file, included: true,
      own: { mode: i.mode, x_col: i.x_col, y_col: i.y_col, A0: i.A0, L0: i.L0, range: i.range ? [...i.range] : null, x2_col: i.x2_col },
    }];
    if (base.length + files.length > MAX_FILES) {
      this.error = { message: `En fazla ${MAX_FILES} numune olabilir (şu an ${base.length}).`, field: 'file' };
      return;
    }
    const mine = ++this.loadSeq;
    const sorted = [...files].sort((a, b) => a.name.localeCompare(b.name, 'tr', { numeric: true }));
    const done = await Promise.allSettled(sorted.map((f) => api.load(f)));
    if (mine !== this.loadSeq) return;
    const infos = done.flatMap((d) => (d.status === 'fulfilled' ? specimensOf(d.value) : []));
    if (!infos.length) {
      this.error = toError((done[0] as PromiseRejectedResult).reason);
      return;
    }
    const shared: Partial<OwnInputs> = {};
    for (const k of ['mode', 'x_col', 'y_col', 'A0', 'L0', 'x2_col'] as const) {
      if (base.every((s) => s.own[k] === base[0].own[k])) (shared as Record<string, unknown>)[k] = base[0].own[k];
    }
    const added = infos.map((info) => {
      const own = { ...ownInputs(info), ...shared };
      if (!info.columns.includes(own.x_col) || !info.columns.includes(own.y_col)) {
        Object.assign(own, { x_col: ownInputs(info).x_col, y_col: ownInputs(info).y_col });
      }
      if (own.x2_col !== null && !info.columns.includes(own.x2_col)) own.x2_col = ownInputs(info).x2_col;
      return { info, own, included: true };
    });
    const bad = sorted.filter((_, k) => done[k].status === 'rejected').map((f) => f.name);
    this.clearTimer();
    this.seq++;
    this.specimens = [...base, ...added];
    this.members = [];
    this.view = AVERAGE;
    this.result = null;
    this.error = null;
    this.skipped = bad.length ? `Okunamadı: ${bad.join(', ')}` : null;
    this.syncInputs();
    await this.runAnalyze();
  }

  private loadSeq = 0;

  private async adopt(fetchInfo: () => Promise<LoadInfo[]>): Promise<boolean> {
    const mineLoad = ++this.loadSeq;
    const empty = !this.file;
    if (empty) this.busy = true;
    let infos: LoadInfo[];
    try {
      infos = await fetchInfo();
    } catch (e) {
      if (mineLoad !== this.loadSeq) return false;
      // A failed load changes nothing: previous file, inputs, result and timers stay as they were.
      this.error = toError(e);
      if (empty) this.busy = false;
      return false;
    }
    if (mineLoad !== this.loadSeq) return false;
    this.clearTimer();
    this.seq++; // drops any in-flight analyze of the previous file
    this.result = null;
    this.error = null;
    this.skipped = null;
    this.members = [];
    this.view = AVERAGE;
    this.specimens = infos.length > 1 ? infos.map((info) => ({ info, own: ownInputs(info), included: true })) : [];
    this.file = infos[0];
    this.inputs = { ...defaultInputs(), ...ownInputs(infos[0]) };
    if (this.multi) this.syncInputs();
    await this.runAnalyze();
    return mineLoad === this.loadSeq;
  }

  reset() {
    this.clearTimer();
    this.seq++;
    this.loadSeq++;
    this.file = null;
    this.specimens = [];
    this.members = [];
    this.view = AVERAGE;
    this.skipped = null;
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
