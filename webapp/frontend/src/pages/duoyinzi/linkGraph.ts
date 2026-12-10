// Pure model for the rclt link map (LinkTab). A path is the unit: one rclt
// rule for one character occurrence, drawn as
//   char -> context (the rule's match sequence) -> lookup -> reading.
// Hover, pinning and replay all resolve to a set of path ids.
import type { GraphData, GraphRule, SimApplied, SimChar } from '../../types'
import { DEFAULT_COLOR, EDGE_COLORS, IGNORE_COLOR } from './colors'

// Rules shown per character before the "show all" toggle
export const RULE_LIMIT = 12

export type ReadingOutcome =
  | { kind: 'reading'; value: string; index: number }
  | { kind: 'keeps-default' }
  | { kind: 'unknown' }

interface NodeBase {
  id: string
  group: number // position of the owning character in the text
  fired: boolean
}

export type LinkNode = NodeBase &
  (
    | { kind: 'char'; column: 0; char: string; defaultReading: string | null }
    | {
        kind: 'context'
        column: 1
        stage: string
        rule: number
        // null when the rule fired on an intermediate glyph that the graph
        // endpoint does not list (it only indexes the base glyph)
        context: string[][] | null
        targetAt: number | null
        ignore: boolean
        // the rule's phrase when every match group is a single character
        phrase: string | null
      }
    | { kind: 'lookup'; column: 2; stage: string; subLookup: string | null } // null = ignore
    | { kind: 'reading'; column: 3; outcome: ReadingOutcome; color: string }
  )

export type NodeKind = LinkNode['kind']

export interface LinkEdge {
  id: string
  from: string
  to: string
  // lookup -> reading edges are shared by every path through that lookup
  pathIds: string[]
  color: string
  ignore: boolean
  fired: boolean
}

export interface LinkPath {
  id: string // `${position}|${lookup}|${rule}`
  group: number
  stage: string // lookup_rclt_N
  nodeIds: string[]
  edgeIds: string[]
  fired: boolean
}

export interface LinkGroup {
  position: number
  char: string
  defaultReading: string | null
  totalRules: number
  hiddenRules: number
}

export interface LinkGraph {
  groups: LinkGroup[]
  nodes: LinkNode[]
  edges: LinkEdge[]
  paths: LinkPath[]
  pathsByNode: Map<string, string[]>
  stages: string[] // rclt lookups in application order
}

const ruleKey = (lookup: string, rule: number) => `${lookup}#${rule}`

const stageNumber = (lookup: string) => Number(/(\d+)$/.exec(lookup)?.[1] ?? 0)

// The graph endpoint only makes sense for non-ASCII characters
export const isHanChar = (char: string) => (char.codePointAt(0) ?? 0) > 0x7f

// Mirror of gsub_checker._glyph_reading: base glyph = readings[0],
// .ssNN = readings[NN-1], .ss00 = pinyin-less.
export function glyphReading(glyph: string, readings: string[]): string | null {
  const suffix = /\.ss(\d{2})$/.exec(glyph)
  if (!suffix) return readings[0] ?? null
  const number = Number(suffix[1])
  return number === 0 ? null : (readings[number - 1] ?? null)
}

function outcomeOf(ignore: boolean, reading: string | null, readings: string[]): ReadingOutcome {
  if (ignore) return { kind: 'keeps-default' }
  if (reading == null) return { kind: 'unknown' }
  return { kind: 'reading', value: reading, index: readings.indexOf(reading) }
}

function colorOf(outcome: ReadingOutcome): string {
  if (outcome.kind === 'keeps-default') return IGNORE_COLOR
  if (outcome.kind === 'unknown' || outcome.index < 0) return DEFAULT_COLOR
  return EDGE_COLORS[outcome.index % EDGE_COLORS.length]
}

// A rule belongs to a character when the character is its substitution or
// ignore target. char_rule_graph also lists rules where the character is
// only context (sub_lookup null, not ignore); those belong to another char.
const targetsChar = (rule: GraphRule) => rule.ignore || rule.sub_lookup !== null

interface PathSpec {
  stage: string
  rule: number
  context: string[][] | null
  targetAt: number | null
  subLookup: string | null
  ignore: boolean
  outcome: ReadingOutcome
}

function specFromRule(rule: GraphRule, readings: string[]): PathSpec {
  return {
    stage: rule.lookup,
    rule: rule.rule,
    context: rule.context,
    targetAt: rule.target_at,
    subLookup: rule.ignore ? null : rule.sub_lookup,
    ignore: rule.ignore,
    outcome: outcomeOf(rule.ignore, rule.output_reading, readings),
  }
}

function specFromApplied(applied: SimApplied, readings: string[]): PathSpec {
  const ignore = applied.ignored === true
  return {
    stage: applied.lookup,
    rule: applied.rule,
    context: null,
    targetAt: null,
    subLookup: ignore ? null : (applied.sub_lookup ?? null),
    ignore,
    outcome: outcomeOf(ignore, applied.to ? glyphReading(applied.to, readings) : null, readings),
  }
}

const phraseOf = (context: string[][] | null) =>
  context && context.every((group) => group.length === 1)
    ? context.map((group) => group[0]).join('')
    : null

export function buildLinkGraph(
  text: string,
  graphs: Record<string, GraphData>,
  sim: SimChar[],
  expanded: ReadonlySet<number> = new Set(),
): LinkGraph {
  const nodes = new Map<string, LinkNode>()
  const edges = new Map<string, LinkEdge>()
  const paths: LinkPath[] = []
  const groups: LinkGroup[] = []
  const stageSet = new Set<string>()

  Array.from(text).forEach((char, position) => {
    const graph = graphs[char]
    const row = sim[position]
    const readings = graph?.readings ?? []
    const defaultReading = row?.default_reading ?? readings[0] ?? null
    const fired = new Set((row?.applied ?? []).map((a) => ruleKey(a.lookup, a.rule)))

    const specs = (graph?.rules ?? []).filter(targetsChar).map((r) => specFromRule(r, readings))
    const known = new Set(specs.map((s) => ruleKey(s.stage, s.rule)))
    for (const applied of row?.applied ?? []) {
      const key = ruleKey(applied.lookup, applied.rule)
      if (!known.has(key)) {
        known.add(key)
        specs.push(specFromApplied(applied, readings))
      }
    }
    specs.forEach((s) => stageSet.add(s.stage))

    const isFired = (s: PathSpec) => fired.has(ruleKey(s.stage, s.rule))
    const ordered = [...specs.filter(isFired), ...specs.filter((s) => !isFired(s))]
    const firedCount = ordered.filter(isFired).length
    const shown = expanded.has(position) ? ordered : ordered.slice(0, firedCount + RULE_LIMIT)

    groups.push({
      position,
      char,
      defaultReading,
      totalRules: specs.length,
      hiddenRules: specs.length - shown.length,
    })

    const charId = `c${position}`
    nodes.set(charId, {
      id: charId,
      kind: 'char',
      column: 0,
      group: position,
      char,
      defaultReading,
      fired: firedCount > 0,
    })

    for (const spec of shown) {
      const pathId = `${position}|${spec.stage}|${spec.rule}`
      const pathFired = isFired(spec)
      const contextId = `x${pathId}`
      const lookupId = `l${position}|${spec.stage}|${spec.subLookup ?? 'ignore'}`
      const outcomeKey =
        spec.outcome.kind === 'reading' ? spec.outcome.value : spec.outcome.kind
      const readingId = `r${position}|${outcomeKey}`
      const color = colorOf(spec.outcome)

      nodes.set(contextId, {
        id: contextId,
        kind: 'context',
        column: 1,
        group: position,
        stage: spec.stage,
        rule: spec.rule,
        context: spec.context,
        targetAt: spec.targetAt,
        ignore: spec.ignore,
        phrase: phraseOf(spec.context),
        fired: pathFired,
      })
      const lookupNode = nodes.get(lookupId)
      nodes.set(lookupId, {
        id: lookupId,
        kind: 'lookup',
        column: 2,
        group: position,
        stage: spec.stage,
        subLookup: spec.subLookup,
        fired: pathFired || (lookupNode?.fired ?? false),
      })
      const readingNode = nodes.get(readingId)
      nodes.set(readingId, {
        id: readingId,
        kind: 'reading',
        column: 3,
        group: position,
        outcome: spec.outcome,
        color,
        fired: pathFired || (readingNode?.fired ?? false),
      })

      const edgeIds = (
        [
          [charId, contextId],
          [contextId, lookupId],
          [lookupId, readingId],
        ] as const
      ).map(([from, to]) => {
        const id = `${from}->${to}`
        const existing = edges.get(id)
        if (existing) {
          existing.pathIds.push(pathId)
          existing.fired ||= pathFired
        } else {
          edges.set(id, { id, from, to, pathIds: [pathId], color, ignore: spec.ignore, fired: pathFired })
        }
        return id
      })

      paths.push({
        id: pathId,
        group: position,
        stage: spec.stage,
        nodeIds: [charId, contextId, lookupId, readingId],
        edgeIds,
        fired: pathFired,
      })
    }
  })

  const pathsByNode = new Map<string, string[]>()
  for (const path of paths) {
    for (const nodeId of path.nodeIds) {
      const list = pathsByNode.get(nodeId)
      if (list) list.push(path.id)
      else pathsByNode.set(nodeId, [path.id])
    }
  }

  return {
    groups,
    nodes: [...nodes.values()],
    edges: [...edges.values()],
    paths,
    pathsByNode,
    stages: [...stageSet].sort((a, b) => stageNumber(a) - stageNumber(b)),
  }
}

// What the user is pointing at (hover) or has pinned (click)
export type Focus = { kind: 'node'; id: string } | { kind: 'edge'; id: string }

// Replay: null = idle (final state); otherwise the state after `stage`
export type Replay = { stage: number; playing: boolean } | null

// Paths to keep at full opacity; null = nothing is focused, nothing dims.
export function highlightedPaths(
  graph: LinkGraph,
  focus: Focus | null,
  replay: Replay,
): ReadonlySet<string> | null {
  if (focus?.kind === 'node') return new Set(graph.pathsByNode.get(focus.id) ?? [])
  if (focus?.kind === 'edge') {
    return new Set(graph.edges.find((e) => e.id === focus.id)?.pathIds ?? [])
  }
  if (replay) {
    const stage = graph.stages[replay.stage]
    return new Set(graph.paths.filter((p) => p.fired && p.stage === stage).map((p) => p.id))
  }
  return null
}

export interface StripReading {
  char: string
  defaultReading: string | null
  reading: string | null // after the replay stage, or final when idle
  changed: boolean // differs from the default reading
  changedNow: boolean // substituted in the current replay stage
}

// Readings shown above each character in the top strip
export function stripReadings(
  sim: SimChar[],
  graphs: Record<string, GraphData>,
  stages: string[],
  replay: Replay,
): StripReading[] {
  return sim.map((row) => {
    const defaultReading = row.default_reading
    if (!replay) {
      return {
        char: row.char,
        defaultReading,
        reading: row.reading,
        changed: row.reading !== defaultReading,
        changedNow: false,
      }
    }
    const readings = graphs[row.char]?.readings ?? []
    const upTo = stageNumber(stages[replay.stage] ?? '')
    const substitutions = row.applied.filter((a) => a.to && stageNumber(a.lookup) <= upTo)
    const last = substitutions.at(-1)
    const reading = last?.to ? glyphReading(last.to, readings) : defaultReading
    return {
      char: row.char,
      defaultReading,
      reading,
      changed: reading !== defaultReading,
      changedNow: substitutions.some((a) => a.lookup === stages[replay.stage]),
    }
  })
}
