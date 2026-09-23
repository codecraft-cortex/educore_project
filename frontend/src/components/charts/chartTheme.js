/**
 * Shared chart theme — soft UI (rounded bars, light grid, pill tooltips).
 * Inspired by modern dashboard references (Skillset / Finexy / Quixotic).
 */
export const CHART = {
  grid: '#EEF2F7',
  axis: '#94A3B8',
  axisMuted: '#CBD5E1',
  tooltip: {
    background: '#FFFFFF',
    border: '1px solid #E2E8F0',
    borderRadius: 14,
    boxShadow: '0 12px 32px rgba(15, 23, 42, 0.08)',
    fontSize: 12,
    color: '#0F172A',
    padding: '10px 12px',
  },
  tooltipLabel: { color: '#64748B', fontWeight: 600, marginBottom: 4 },
  /** Primary series (school dashboards) */
  primary: '#0D9488',
  primarySoft: '#5EEAD4',
  primaryDark: '#0F172A',
  secondary: '#6366F1',
  amber: '#F59E0B',
  danger: '#F43F5E',
  /** Soft multi-series palette */
  palette: ['#0D9488', '#6366F1', '#F59E0B', '#F43F5E', '#0EA5E9', '#8B5CF6', '#14B8A6'],
  barRadius: [14, 14, 14, 14],
  barRadiusTop: [14, 14, 0, 0],
  barSize: 28,
  areaOpacity: 0.18,
  strokeWidth: 2.5,
  pieInner: 54,
  pieOuter: 74,
  piePad: 4,
};

export const chartTooltipProps = (formatter) => ({
  contentStyle: CHART.tooltip,
  labelStyle: CHART.tooltipLabel,
  cursor: { fill: 'rgba(15, 23, 42, 0.04)' },
  ...(formatter ? { formatter } : {}),
});

export const axisTick = { fill: CHART.axis, fontSize: 11 };
export const axisTickSmall = { fill: CHART.axis, fontSize: 10 };
