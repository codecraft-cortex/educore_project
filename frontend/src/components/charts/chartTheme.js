/**
 * Shared chart theme — « encre + papier », tableaux de bord clairs.
 *
 * Volonté : des graphiques qui ressemblent à un produit SaaS édité, pas à un
 * template — grille quasi invisible, axes muets, série principale aux couleurs
 * de marque, infobulle en pastille et chiffres tabulaires.
 *
 * Toutes les pages (Dashboard, Élèves, Finances) passent par ce fichier :
 * changer une valeur ici harmonise l'ensemble des graphiques de l'espace école.
 */
export const CHART = {
  /* Surfaces */
  grid: '#F1F5F9',
  gridStrong: '#E2E8F0',

  /* Axes */
  axis: '#94A3B8',
  axisMuted: '#CBD5E1',
  axisText: '#64748B',

  /* Infobulle */
  tooltip: {
    background: '#FFFFFF',
    border: '1px solid #E2E8F0',
    borderRadius: 14,
    boxShadow: '0 18px 40px -14px rgba(15, 23, 42, 0.28)',
    fontSize: 13,
    color: '#0F172A',
    padding: '10px 13px',
  },
  tooltipLabel: {
    color: '#64748B',
    fontWeight: 700,
    fontSize: 11,
    letterSpacing: '0.06em',
    textTransform: 'uppercase',
    marginBottom: 6,
  },

  /* Séries */
  primary: '#2563EB',
  primarySoft: '#93C5FD',
  primaryDark: '#1D4ED8',
  secondary: '#10B981',
  amber: '#F59E0B',
  danger: '#EF4444',

  /* Palette catégorielle — alignée sur la charte de marque */
  palette: ['#2563EB', '#10B981', '#F59E0B', '#8B5CF6', '#06B6D4', '#EF4444', '#64748B'],

  /* Barres */
  barRadius: [8, 8, 8, 8],
  barRadiusTop: [10, 10, 0, 0],
  barSize: 26,
  barGap: 14,

  /* Aires */
  areaOpacity: 0.18,
  strokeWidth: 3,

  /* Anneau */
  pieInner: 56,
  pieOuter: 78,
  piePad: 3,
  pieStroke: '#FFFFFF',
  pieStrokeWidth: 3,

  fontFamily:
    "'Inter', 'Manrope', system-ui, -apple-system, 'Segoe UI', sans-serif",
};

export const chartTooltipProps = (formatter) => ({
  contentStyle: CHART.tooltip,
  labelStyle: CHART.tooltipLabel,
  itemStyle: { fontWeight: 600 },
  cursor: { fill: 'rgba(37, 99, 235, 0.06)', radius: 8 },
  ...(formatter ? { formatter } : {}),
});

export const axisTick = {
  fill: CHART.axis,
  fontSize: 11,
  fontWeight: 500,
  fontFamily: CHART.fontFamily,
};

export const axisTickSmall = {
  fill: CHART.axis,
  fontSize: 10,
  fontWeight: 500,
  fontFamily: CHART.fontFamily,
};

/** Dégradé vertical (aire) — à placer dans <defs> du graphique. */
export const areaGradientStops = (color = CHART.primary, strong = 0.3, weak = 0.02) => [
  { offset: '0%', stopColor: color, stopOpacity: strong },
  { offset: '100%', stopColor: color, stopOpacity: weak },
];

/** Formateur compact des abscisses monétaires (1,2 M · 345 k). */
export const compactMoney = (locale = 'fr-FR') => (v) => {
  const n = Number(v) || 0;
  if (Math.abs(n) >= 1_000_000) {
    return `${new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(n / 1_000_000)} M`;
  }
  if (Math.abs(n) >= 1_000) {
    return `${new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(n / 1_000)} k`;
  }
  return new Intl.NumberFormat(locale).format(n);
};
