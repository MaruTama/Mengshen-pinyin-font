import { useQueries, useQuery, type UseQueryResult } from '@tanstack/react-query'
import { Pause, Play, RotateCcw } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { request } from '../../api'
import { Button, Input, Spinner } from '../../components/ui'
import { displayError } from '../../i18n/apiError'
import type { GraphData, SimChar } from '../../types'
import { useProject } from '../ProjectLayout'
import { LinkDiagram } from './LinkDiagram'
import {
  buildLinkGraph,
  highlightedPaths,
  isHanChar,
  stripReadings,
  type Focus,
  type LinkGraph,
  type Replay,
} from './linkGraph'

// Longer texts make the diagram too tall to follow
const MAX_CHARS = 12
const STEP_MS = 1800

// Module-level so useQueries keeps the combined result stable between renders
function combineGraphs(results: UseQueryResult<GraphData>[]) {
  const graphs: Record<string, GraphData> = {}
  for (const result of results) if (result.data) graphs[result.data.char] = result.data
  return {
    graphs,
    ready: results.every((r) => r.isSuccess),
    fetching: results.some((r) => r.isFetching),
    error: results.find((r) => r.error)?.error ?? null,
  }
}

export function LinkTab() {
  const { projectId } = useProject()
  const { t } = useTranslation()
  const [input, setInput] = useState('着急去银行')
  const [text, setText] = useState('着急去银行')
  const [expanded, setExpanded] = useState<ReadonlySet<number>>(new Set())
  const [hover, setHover] = useState<Focus | null>(null)
  const [pinned, setPinned] = useState<Focus | null>(null)
  const [replay, setReplay] = useState<Replay>(null)

  const show = (value: string) => {
    const trimmed = Array.from(value.trim()).slice(0, MAX_CHARS).join('')
    if (!trimmed) return
    setInput(trimmed)
    setText(trimmed)
    setExpanded(new Set())
    // the node under the cursor unmounts without a mouseleave
    setHover(null)
    setPinned(null)
    setReplay(null)
  }

  const sim = useQuery({
    queryKey: ['gsub-simulate', projectId, text],
    queryFn: () =>
      request<{ text: string; chars: SimChar[] }>(`/api/projects/${projectId}/gsub/simulate`, {
        method: 'POST',
        body: JSON.stringify({ text }),
      }),
    enabled: text.length > 0,
    retry: false,
  })

  const chars = useMemo(() => [...new Set(Array.from(text).filter(isHanChar))], [text])
  const graphQueries = useQueries({
    combine: combineGraphs,
    queries: chars.map((char) => ({
      queryKey: ['gsub-graph', projectId, char],
      queryFn: () =>
        request<GraphData>(`/api/projects/${projectId}/gsub/graph/${encodeURIComponent(char)}`),
      retry: false,
    })),
  })

  const { graphs, ready: graphsReady } = graphQueries
  const error = sim.error ?? graphQueries.error

  const graph: LinkGraph | null = useMemo(
    () =>
      sim.data && graphsReady
        ? buildLinkGraph(sim.data.text, graphs, sim.data.chars, expanded)
        : null,
    [sim.data, graphsReady, graphs, expanded],
  )

  // Advance the replay while it plays; stop on the last stage
  useEffect(() => {
    if (!replay?.playing || !graph) return
    const last = graph.stages.length - 1
    const timer = setTimeout(() => {
      setReplay(
        replay.stage < last
          ? { stage: replay.stage + 1, playing: true }
          : { stage: replay.stage, playing: false },
      )
    }, STEP_MS)
    return () => clearTimeout(timer)
  }, [replay, graph])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setPinned(null)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const focus = pinned ?? hover
  const highlighted = graph ? highlightedPaths(graph, focus, replay) : null
  const strip = graph && sim.data ? stripReadings(sim.data.chars, graphs, graph.stages, replay) : []
  const currentStage = graph && replay ? graph.stages[replay.stage] : null

  const togglePlay = () => {
    if (!graph || graph.stages.length === 0) return
    if (replay?.playing) setReplay({ stage: replay.stage, playing: false })
    else if (!replay || replay.stage >= graph.stages.length - 1) setReplay({ stage: 0, playing: true })
    else setReplay({ stage: replay.stage, playing: true })
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <div className="space-y-2 border-b border-line px-6 py-3">
        <div className="flex items-center gap-3">
          <Input
            className="max-w-[14rem] text-lg"
            value={input}
            maxLength={MAX_CHARS}
            placeholder={t('duoyinzi.link.placeholder')}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') show(input)
            }}
          />
          <Button onClick={() => show(input)} disabled={!input.trim()}>
            {t('duoyinzi.graph.show')}
          </Button>
          <span className="text-xs text-slate-500">
            {t('duoyinzi.link.maxChars', { count: MAX_CHARS })}
          </span>
          {(sim.isFetching || graphQueries.fetching) && <Spinner />}
        </div>
        <p className="max-w-4xl text-xs leading-relaxed text-slate-600">
          {t('duoyinzi.link.legend')}
        </p>
      </div>

      {error ? (
        <div className="flex flex-1 items-center justify-center p-10 text-center">
          <div>
            <p className="text-slate-300">{displayError(error)}</p>
            <p className="mt-2 text-sm text-slate-500">{t('duoyinzi.gsub.prepareRequired')}</p>
          </div>
        </div>
      ) : !graph || !sim.data ? (
        <div className="flex flex-1 items-center justify-center">
          <Spinner />
        </div>
      ) : (
        <>
          <div className="flex flex-wrap items-end gap-6 border-b border-line px-6 py-4">
            <div className="flex items-end gap-1">
              {strip.map((cell, index) => (
                <div key={index} className="flex w-14 flex-col items-center">
                  <span
                    className={`h-5 text-sm transition-colors duration-150 ${
                      cell.changedNow
                        ? 'font-semibold text-white'
                        : cell.changed
                          ? 'text-accent-hover'
                          : 'text-slate-400'
                    }`}
                  >
                    {cell.reading ?? ''}
                  </span>
                  <span className="h-4 text-[10px] text-slate-600 line-through">
                    {cell.changed ? (cell.defaultReading ?? '') : ''}
                  </span>
                  <span className="text-4xl leading-tight text-slate-100">{cell.char}</span>
                </div>
              ))}
            </div>

            <div className="flex min-w-[18rem] flex-1 flex-col gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  variant="ghost"
                  className="flex items-center gap-1.5 px-3 py-1.5"
                  disabled={graph.stages.length === 0}
                  onClick={togglePlay}
                >
                  {replay?.playing ? <Pause size={14} /> : <Play size={14} />}
                  {t(replay?.playing ? 'duoyinzi.link.pause' : 'duoyinzi.link.replay')}
                </Button>
                {graph.stages.map((stage, index) => (
                  <button
                    key={stage}
                    onClick={() => setReplay({ stage: index, playing: false })}
                    className={`rounded-md px-2 py-1 font-mono text-[11px] transition-colors ${
                      replay?.stage === index
                        ? 'bg-accent/20 text-accent-hover'
                        : 'text-slate-500 hover:bg-surface-overlay'
                    }`}
                  >
                    {stage.replace('lookup_', '')}
                  </button>
                ))}
                {replay && (
                  <button
                    onClick={() => setReplay(null)}
                    className="flex items-center gap-1 rounded-md px-2 py-1 text-[11px] text-slate-500 hover:bg-surface-overlay"
                  >
                    <RotateCcw size={12} />
                    {t('duoyinzi.link.final')}
                  </button>
                )}
              </div>
              <p className="text-xs leading-relaxed text-slate-400">
                {currentStage
                  ? `${t('duoyinzi.link.stageLabel', {
                      stage: currentStage.replace('lookup_', ''),
                      current: replay!.stage + 1,
                      total: graph.stages.length,
                    })} ${t(`duoyinzi.link.stageHelp.${currentStage.replace('lookup_', '')}`, {
                      defaultValue: t('duoyinzi.link.stageHelp.other'),
                    })}${
                      highlighted && highlighted.size === 0
                        ? ` ${t('duoyinzi.link.stageNothing')}`
                        : ''
                    }`
                  : t('duoyinzi.link.finalHelp')}
              </p>
            </div>
          </div>

          <div className="flex-1 overflow-auto px-6 pb-6" onClick={() => setPinned(null)}>
            {graph.paths.length === 0 && (
              <p className="pt-3 text-sm text-slate-500">{t('duoyinzi.link.noRules')}</p>
            )}
            <LinkDiagram
              graph={graph}
              highlighted={highlighted}
              pinned={pinned}
              onHover={setHover}
              onPin={setPinned}
              onExpand={(position) => setExpanded(new Set(expanded).add(position))}
              onPhrase={show}
            />
          </div>
        </>
      )}
    </div>
  )
}
