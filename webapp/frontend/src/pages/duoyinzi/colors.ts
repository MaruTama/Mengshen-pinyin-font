// Reading-slot colors shared between the pattern tree (DuoyinziTab), the
// GSUB rule graph (GsubTab) and the link map (LinkTab) so a given reading
// index reads the same in every view.
export const SS_COLORS = [
  'text-emerald-400 border-emerald-500/40 bg-emerald-500/10',
  'text-sky-400 border-sky-500/40 bg-sky-500/10',
  'text-amber-400 border-amber-500/40 bg-amber-500/10',
  'text-rose-400 border-rose-500/40 bg-rose-500/10',
]

// SVG stroke colors matching SS_COLORS order (emerald/sky/amber/rose)
export const EDGE_COLORS = ['#34d399', '#38bdf8', '#fbbf24', '#fb7185']
export const IGNORE_COLOR = '#f43f5e'
export const DEFAULT_COLOR = '#64748b'
