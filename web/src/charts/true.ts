import type { AnalyzeResult } from '../lib/api';
import { axis, baseLayout, sdBand, type ChartColors } from './theme';
import type { Figure } from './eng';

/** True plastic stress-strain with the fitted hardening models. */
export function trueFigure(result: AnalyzeResult, c: ChartColors): Figure {
  const t = result.charts.true;
  const data: Record<string, any>[] = [
    ...sdBand(c, t.eps_p, t.sigma_p, t.sd),
    { x: t.eps_p, y: t.sigma_p, name: 'Gerçek plastik (ölçüm)', mode: 'lines', line: { color: c.s1, width: 2.5 }, hoverinfo: 'none' },
  ];
  const styles = [[c.s2, 'dash'], [c.s3, 'dot']];
  (result.charts.models ?? []).forEach((m: any, i: number) => {
    const [color, dash] = styles[i % styles.length];
    data.push({ x: m.x, y: m.y, name: m.model, mode: 'lines', line: { color, width: 1.5, dash }, hoverinfo: 'none' });
  });
  const layout = baseLayout(c);
  layout.xaxis = axis(c, 'Gerçek plastik gerinim, εp (–)', false);
  layout.yaxis = axis(c, 'Gerçek gerilme, MPa', true);
  return { data, layout };
}
