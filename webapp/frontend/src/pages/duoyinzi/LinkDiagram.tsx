import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { SS_COLORS } from './colors'
import type { Focus, LinkEdge, LinkGraph, LinkNode } from './linkGraph'

// Column geometry: char -> context -> lookup -> reading
const COLUMNS = [
  { x: 12, w: 84 },
  { x: 150, w: 300 },
  { x: 510, w: 200 },
  { x: 770, w: 160 },
] as const
const WIDTH = 950
const ROW_H = 44
const BAND_PAD_TOP = 30
const BAND_PAD_BOTTOM = 12
const TOGGLE_H = 30
const BAND_GAP = 10
const NODE_H = { char: 48, context: 32, lookup: 30, reading: 30 } as const

interface Box {
  x: number
  y: number // vertical center
  w: number
  h: number
}

interface Band {
  position: number
  top: number
  height: number
}

// Place nodes per group: contexts one per row, then each lookup/reading at
// the mean height of its sources, pushed apart so they never overlap.
function layout(graph: LinkGraph) {
  const boxes = new Map<string, Box>()
  const bands: Band[] = []
  const sourcesOf = new Map<string, string[]>()
  for (const edge of graph.edges) {
    sourcesOf.set(edge.to, [...(sourcesOf.get(edge.to) ?? []), edge.from])
  }
  const place = (node: LinkNode, y: number) => {
    const column = COLUMNS[node.column]
    boxes.set(node.id, { x: column.x, y, w: column.w, h: NODE_H[node.kind] })
  }
  const meanSourceY = (id: string, fallback: number) => {
    const ys = (sourcesOf.get(id) ?? []).map((s) => boxes.get(s)?.y ?? fallback)
    return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : fallback
  }
  const spread = (nodes: LinkNode[], first: number) => {
    let previous = first - ROW_H
    const order = nodes
      .map((node) => ({ node, y: meanSourceY(node.id, first) }))
      .sort((a, b) => a.y - b.y)
    for (const { node, y } of order) {
      previous = Math.max(y, previous + ROW_H * 0.85)
      place(node, previous)
    }
    return previous
  }

  let top = 0
  for (const group of graph.groups) {
    const inGroup = graph.nodes.filter((n) => n.group === group.position)
    const byColumn = (column: number) => inGroup.filter((n) => n.column === column)
    const firstY = top + BAND_PAD_TOP + ROW_H / 2
    const contexts = byColumn(1)
    contexts.forEach((node, i) => place(node, firstY + i * ROW_H))
    const lastContextY = firstY + Math.max(contexts.length - 1, 0) * ROW_H
    for (const node of byColumn(0)) place(node, (firstY + lastContextY) / 2)
    const lastLookupY = spread(byColumn(2), firstY)
    const lastReadingY = spread(byColumn(3), firstY)
    const bottom =
      Math.max(lastContextY, lastLookupY, lastReadingY) +
      ROW_H / 2 +
      BAND_PAD_BOTTOM +
      (group.hiddenRules > 0 ? TOGGLE_H : 0)
    bands.push({ position: group.position, top, height: bottom - top })
    top = bottom + BAND_GAP
  }
  return { boxes, bands, height: Math.max(top - BAND_GAP, 0) }
}

const edgePath = (from: Box, to: Box) => {
  const x1 = from.x + from.w
  const x2 = to.x
  const bend = Math.max((x2 - x1) / 2, 24)
  return `M ${x1} ${from.y} C ${x1 + bend} ${from.y}, ${x2 - bend} ${to.y}, ${x2} ${to.y}`
}

export interface LinkDiagramProps {
  graph: LinkGraph
  highlighted: ReadonlySet<string> | null
  pinned: Focus | null
  onHover: (focus: Focus | null) => void
  onPin: (focus: Focus | null) => void
  onExpand: (position: number) => void
  onPhrase: (phrase: string) => void
}

export function LinkDiagram({
  graph,
  highlighted,
  pinned,
  onHover,
  onPin,
  onExpand,
  onPhrase,
}: LinkDiagramProps) {
  const { t } = useTranslation()
  const { boxes, bands, height } = useMemo(() => layout(graph), [graph])

  const isLit = (pathIds: readonly string[]) =>
    highlighted === null || pathIds.some((id) => highlighted.has(id))
  const pin = (focus: Focus) =>
    onPin(pinned?.kind === focus.kind && pinned.id === focus.id ? null : focus)
  const groupOf = new Map(graph.groups.map((g) => [g.position, g]))
  const headers = ['char', 'context', 'lookup', 'reading'] as const

  return (
    <div style={{ width: WIDTH }}>
      <div className="sticky top-0 z-20 h-8 border-b border-line bg-surface">
        {headers.map((key, column) => (
          <div
            key={key}
            className="absolute top-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500"
            style={{ left: COLUMNS[column].x }}
          >
            {t(`duoyinzi.link.column.${key}`)}
          </div>
        ))}
      </div>

      <div className="relative mt-3" style={{ height }}>
        {bands.map((band) => {
          const group = groupOf.get(band.position)!
          return (
            <div
              key={band.position}
              className="absolute left-0 rounded-xl border border-line/70 bg-surface-raised/40"
              style={{ top: band.top, height: band.height, width: WIDTH }}
            >
              <span className="absolute left-3 top-1.5 text-[11px] text-slate-500">
                {t('duoyinzi.link.groupLabel', {
                  index: band.position + 1,
                  char: group.char,
                  count: group.totalRules,
                })}
              </span>
              {group.hiddenRules > 0 && (
                <button
                  className="absolute bottom-2 text-xs text-accent-hover hover:underline"
                  style={{ left: COLUMNS[1].x }}
                  onClick={(e) => {
                    e.stopPropagation()
                    onExpand(band.position)
                  }}
                >
                  {t('duoyinzi.link.showAll', { count: group.totalRules })}
                </button>
              )}
            </div>
          )
        })}

        <svg className="pointer-events-none absolute inset-0" width={WIDTH} height={height}>
          {graph.edges.map((edge) => (
            <Edge
              key={edge.id}
              edge={edge}
              d={edgePath(boxes.get(edge.from)!, boxes.get(edge.to)!)}
              lit={isLit(edge.pathIds)}
              focused={highlighted !== null && isLit(edge.pathIds)}
              onHover={onHover}
              onPin={pin}
            />
          ))}
        </svg>

        {graph.nodes.map((node) => {
          const box = boxes.get(node.id)!
          const lit = isLit(graph.pathsByNode.get(node.id) ?? [])
          const focus: Focus = { kind: 'node', id: node.id }
          return (
            <div
              key={node.id}
              className={`absolute z-10 flex cursor-pointer items-center transition-opacity duration-150 ${
                lit ? 'opacity-100' : 'opacity-[0.15]'
              }`}
              style={{ left: box.x, top: box.y - box.h / 2, width: box.w, height: box.h }}
              onMouseEnter={() => onHover(focus)}
              onMouseLeave={() => onHover(null)}
              onClick={(e) => {
                e.stopPropagation()
                pin(focus)
              }}
            >
              <NodeBody node={node} onPhrase={onPhrase} />
            </div>
          )
        })}
      </div>
    </div>
  )
}

function Edge({
  edge,
  d,
  lit,
  focused,
  onHover,
  onPin,
}: {
  edge: LinkEdge
  d: string
  lit: boolean
  focused: boolean
  onHover: (focus: Focus | null) => void
  onPin: (focus: Focus) => void
}) {
  const focus: Focus = { kind: 'edge', id: edge.id }
  const opacity = !lit ? 0.15 : focused || edge.fired ? 1 : 0.6
  return (
    <g className="transition-opacity duration-150" opacity={opacity}>
      <path
        d={d}
        stroke={edge.color}
        strokeWidth={focused ? 3 : edge.fired ? 2 : 1.4}
        strokeDasharray={edge.ignore ? '5 4' : undefined}
        fill="none"
        className="transition-[stroke-width] duration-150"
      />
      {edge.fired && <path d={d} className="link-flow" fill="none" />}
      <path
        d={d}
        stroke="transparent"
        strokeWidth={12}
        fill="none"
        pointerEvents="stroke"
        className="cursor-pointer"
        onMouseEnter={() => onHover(focus)}
        onMouseLeave={() => onHover(null)}
        onClick={(e) => {
          e.stopPropagation()
          onPin(focus)
        }}
      />
    </g>
  )
}

const FIRED_RING = 'ring-2 ring-accent-hover/80 shadow-[0_0_14px_rgba(129,140,248,0.35)]'

function NodeBody({ node, onPhrase }: { node: LinkNode; onPhrase: (phrase: string) => void }) {
  const { t } = useTranslation()
  switch (node.kind) {
    case 'char':
      return (
        <div
          className={`flex h-full w-full flex-col items-center justify-center rounded-xl border border-line bg-surface-overlay ${
            node.fired ? FIRED_RING : ''
          }`}
        >
          <span className="text-[10px] leading-none text-slate-500">{node.defaultReading ?? '—'}</span>
          <span className="text-2xl leading-tight text-slate-100">{node.char}</span>
        </div>
      )
    case 'context': {
      const { phrase } = node
      return (
        <div
          className={`flex h-full w-full items-center gap-1 overflow-hidden rounded-lg px-2 ${
            node.fired ? `bg-accent/10 ${FIRED_RING}` : 'bg-surface/60'
          }`}
        >
          <span className="mr-1 shrink-0 font-mono text-[9px] text-slate-600">
            {node.stage.replace('lookup_', '')} #{node.rule}
          </span>
          {node.context === null ? (
            <span className="text-[11px] italic text-slate-500">
              {t('duoyinzi.link.unknownContext')}
            </span>
          ) : (
            node.context.map((group, index) => (
              <span
                key={index}
                title={phrase ? t('duoyinzi.link.usePhrase', { phrase }) : group.join(' ')}
                onClick={
                  phrase
                    ? (e) => {
                        e.stopPropagation()
                        onPhrase(phrase)
                      }
                    : undefined
                }
                className={`shrink-0 rounded px-1.5 py-0.5 text-sm leading-none ${
                  index === node.targetAt
                    ? node.ignore
                      ? 'bg-rose-500/15 text-rose-300 ring-1 ring-rose-500/50'
                      : 'bg-accent/15 text-accent-hover ring-1 ring-accent/40'
                    : 'bg-surface-overlay text-slate-400'
                } ${phrase ? 'hover:text-white hover:underline' : ''}`}
              >
                {group.length > 2 ? `${group.slice(0, 2).join('')}…` : group.join('')}
              </span>
            ))
          )}
        </div>
      )
    }
    case 'lookup':
      return (
        <div
          className={`flex h-full w-full items-center justify-center gap-1 rounded-lg border px-2 font-mono text-[11px] ${
            node.subLookup === null
              ? 'border-rose-500/50 bg-rose-500/10 text-rose-300'
              : 'border-line bg-surface-raised text-slate-300'
          } ${node.fired ? FIRED_RING : ''}`}
        >
          <span className="text-slate-500">{node.stage.replace('lookup_', '')}</span>
          <span>→</span>
          <span>
            {node.subLookup === null
              ? t('duoyinzi.graph.ignoreNode')
              : node.subLookup.replace('lookup_', '')}
          </span>
        </div>
      )
    case 'reading': {
      const { outcome } = node
      const tone =
        outcome.kind === 'reading' && outcome.index >= 0
          ? SS_COLORS[outcome.index % SS_COLORS.length]
          : 'border-line bg-surface text-slate-400'
      return (
        <div
          className={`flex h-full w-full items-center justify-center rounded-full border px-2 text-sm ${tone} ${
            node.fired ? FIRED_RING : ''
          }`}
        >
          {outcome.kind === 'reading' ? (
            outcome.value
          ) : outcome.kind === 'keeps-default' ? (
            <span className="text-xs">{t('duoyinzi.graph.defaultOutput')}</span>
          ) : (
            '?'
          )}
        </div>
      )
    }
  }
}
