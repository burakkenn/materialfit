/** Saving an export: the system "Save as" window where the browser has one, else a plain download. */

type Writable = { write(data: Blob): Promise<void> | void; close(): Promise<void> | void };
type Picker = (opts: {
  suggestedName: string;
  types: { description: string; accept: Record<string, string[]> }[];
}) => Promise<{ createWritable(): Promise<Writable> }>;

export interface SaveEnv {
  picker?: Picker;
  download?: (blob: Blob, name: string) => void;
}

/** "<file name>_ansys.csv"; for the average "<first file>_ortalama_<n>_numune_ansys.csv". */
export function csvName(fileName: string, averageOf?: number): string {
  let stem = fileName.replace(/\s*#(\d+)$/, '_$1').replace(/\.[A-Za-z0-9]{1,5}(?=(_\d+)?$)/, '');
  stem = stem.replace(/[<>:"/\|?*\u0000-\u001f]+/g, '_').replace(/\s+/g, '_').replace(/^[._]+|[._]+$/g, '');
  if (!stem) stem = 'materialfit';
  if (averageOf && averageOf > 1) stem += `_ortalama_${averageOf}_numune`;
  return `${stem}_ansys.csv`;
}

function browserDownload(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function defaultEnv(): SaveEnv {
  const w = typeof window === 'undefined' ? undefined : (window as unknown as { showSaveFilePicker?: Picker });
  return { picker: w?.showSaveFilePicker?.bind(w), download: browserDownload };
}

/** 'saved' (to the place the user chose), 'downloaded' (Downloads folder) or 'cancelled'. */
export async function saveBlob(blob: Blob, name: string, env: SaveEnv = defaultEnv()):
    Promise<'saved' | 'downloaded' | 'cancelled'> {
  if (env.picker) {
    try {
      const handle = await env.picker({
        suggestedName: name,
        types: [{ description: 'CSV dosyası', accept: { 'text/csv': ['.csv'] } }],
      });
      const out = await handle.createWritable();
      await out.write(blob);
      await out.close();
      return 'saved';
    } catch (e) {
      if (e instanceof DOMException && e.name === 'AbortError') return 'cancelled';
      throw e;
    }
  }
  (env.download ?? browserDownload)(blob, name);
  return 'downloaded';
}
