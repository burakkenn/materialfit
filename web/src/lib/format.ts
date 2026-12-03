export function num(v: number | null, digits: number): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '—';
  return v.toFixed(digits).replace('.', ',');
}
export const gpa = (eMpa: number | null): string => num(eMpa === null ? null : eMpa / 1000, 1);
export const pct = (fraction: number | null): string => num(fraction === null ? null : fraction * 100, 1);
export const mpa = (v: number | null): string => num(v, 0);
