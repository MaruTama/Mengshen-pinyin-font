import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { Button, Progress, Spinner } from '../../components/ui'
import { apiErrorCode, displayError } from '../../i18n/apiError'
import { useProject } from '../ProjectLayout'

// Shown where a GSUB view cannot load. When the cause is a project with no
// template, runs prepare in place and reloads the GSUB queries when it finishes.
export function GsubLoadError({ error }: { error: unknown }) {
  const { project, projectId } = useProject()
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const needsPrepare = apiErrorCode(error) === 'prepare_incomplete'
  const status = project?.tasks.prepare.status
  const running = status === 'running'

  useQuery({
    queryKey: ['project', projectId, 'poll'],
    queryFn: async () => {
      const fresh = await api.getProject(projectId)
      queryClient.setQueryData(['project', projectId], fresh)
      return fresh
    },
    refetchInterval: 1000,
    enabled: needsPrepare && running,
  })

  useEffect(() => {
    if (!needsPrepare || status !== 'done') return
    void queryClient.invalidateQueries({
      predicate: (query) => String(query.queryKey[0]).startsWith('gsub'),
    })
  }, [needsPrepare, status, queryClient])

  const startPrepare = useMutation({
    mutationFn: () => api.startPrepare(projectId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['project', projectId] }),
  })

  const failure = startPrepare.error ?? (status === 'error' ? project?.tasks.prepare.error : null)

  if (!needsPrepare) {
    return (
      <div className="flex flex-1 items-center justify-center p-10 text-center">
        <p className="text-slate-300">{displayError(error)}</p>
      </div>
    )
  }

  return (
    <div className="flex flex-1 items-center justify-center p-10 text-center">
      <div className="w-full max-w-md">
        <p className="text-slate-300">{displayError(error)}</p>
        <p className="mt-2 text-sm text-slate-500">{t('duoyinzi.gsub.prepareRequired')}</p>
        {running ? (
          <div className="mt-5 space-y-2">
            <p className="flex items-center justify-center gap-2 text-sm text-accent-hover">
              <Spinner /> {t('nav.preparingTemplate')}
            </p>
            <Progress value={project?.tasks.prepare.progress ?? 0} />
          </div>
        ) : (
          <Button
            className="mt-5"
            disabled={startPrepare.isPending || status === 'done'}
            onClick={() => startPrepare.mutate()}
          >
            {t('build.prepareAction')}
          </Button>
        )}
        {failure != null && (
          <p className="mt-3 text-sm text-rose-400">
            {typeof failure === 'string' ? failure : displayError(failure)}
          </p>
        )}
      </div>
    </div>
  )
}
