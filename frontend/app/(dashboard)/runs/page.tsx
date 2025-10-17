"use client"

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { CheckCircle2, XCircle, Loader2, Clock, Zap } from 'lucide-react'
import { useRuns, useRunsByDate } from '@/lib/hooks/use-runs'
import { RunDetailModal } from '@/components/runs/run-detail-modal'
import type { Run, RunStatus } from '@/lib/api/runs'

/**
 * Run History Page
 *
 * Displays all prompt execution runs with:
 * - Reverse chronological order
 * - Status badges
 * - Metadata preview
 * - Filters (status)
 * - Click to view details
 */
export default function RunsPage() {
  const router = useRouter()
  const [statusFilter, setStatusFilter] = useState<RunStatus | 'all'>('all')
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null)

  // Fetch runs with filters
  const { data: runs, isLoading } = useRuns(
    statusFilter !== 'all' ? { status: statusFilter } : undefined
  )

  // Group runs by date
  const { data: runsByDate } = useRunsByDate(
    statusFilter !== 'all' ? { status: statusFilter } : undefined
  )

  // Render status badge
  const renderStatusBadge = (status: RunStatus) => {
    switch (status) {
      case 'completed':
        return (
          <Badge variant="default" className="gap-1 bg-green-600">
            <CheckCircle2 className="h-3 w-3" />
            Completed
          </Badge>
        )
      case 'failed':
        return (
          <Badge variant="destructive" className="gap-1">
            <XCircle className="h-3 w-3" />
            Failed
          </Badge>
        )
      case 'running':
        return (
          <Badge className="gap-1">
            <Loader2 className="h-3 w-3 animate-spin" />
            Running
          </Badge>
        )
      default:
        return <Badge variant="outline">{status}</Badge>
    }
  }

  // Render run card
  const renderRunCard = (run: Run) => (
    <Card
      key={run.id}
      className="cursor-pointer hover:bg-accent transition-colors"
      onClick={() => setSelectedRunId(run.id)}
    >
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            {/* Provider and Model */}
            <div className="flex items-center gap-2 mb-2">
              <Badge variant="outline" className="text-xs">
                {run.provider}
              </Badge>
              <span className="text-xs text-muted-foreground">{run.model}</span>
              {renderStatusBadge(run.status)}
            </div>

            {/* Prompt text preview */}
            <p className="text-sm font-medium mb-2 line-clamp-2">
              {run.prompt_text}
            </p>

            {/* Variables */}
            {Object.keys(run.variables).length > 0 && (
              <div className="flex flex-wrap gap-1 mb-2">
                {Object.entries(run.variables).slice(0, 3).map(([key, value]) => (
                  <span
                    key={key}
                    className="text-xs bg-muted px-2 py-0.5 rounded"
                  >
                    {key}: {String(value).substring(0, 20)}
                    {String(value).length > 20 ? '...' : ''}
                  </span>
                ))}
                {Object.keys(run.variables).length > 3 && (
                  <span className="text-xs text-muted-foreground">
                    +{Object.keys(run.variables).length - 3} more
                  </span>
                )}
              </div>
            )}

            {/* Metadata */}
            <div className="flex items-center gap-3 text-xs text-muted-foreground">
              <div className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {new Date(run.created_at).toLocaleString()}
              </div>
              {run.total_tokens && (
                <div className="flex items-center gap-1">
                  <Zap className="h-3 w-3" />
                  {run.total_tokens.toLocaleString()} tokens
                </div>
              )}
              {run.cost && (
                <div>${run.cost.toFixed(4)}</div>
              )}
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )

  return (
    <div className="container max-w-6xl py-8">
      {/* Header */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">Run History</h1>
          <p className="text-muted-foreground">
            View all your prompt executions and their results
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-4 mb-6">
        <div className="flex items-center gap-2">
          <label htmlFor="status-filter" className="text-sm font-medium">
            Status:
          </label>
          <Select
            value={statusFilter}
            onValueChange={(value) => setStatusFilter(value as RunStatus | 'all')}
          >
            <SelectTrigger id="status-filter" className="w-[180px]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
              <SelectItem value="failed">Failed</SelectItem>
              <SelectItem value="running">Running</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {runs && runs.length > 0 && (
          <div className="text-sm text-muted-foreground">
            {runs.length} {runs.length === 1 ? 'run' : 'runs'}
          </div>
        )}
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      )}

      {/* Empty state */}
      {!isLoading && (!runs || runs.length === 0) && (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Zap className="h-12 w-12 text-muted-foreground mb-4 opacity-20" />
            <h3 className="text-lg font-medium mb-2">No runs yet</h3>
            <p className="text-sm text-muted-foreground mb-4 text-center max-w-sm">
              {statusFilter !== 'all'
                ? `No ${statusFilter} runs found. Try changing the filter.`
                : 'Execute a prompt to see your run history here.'}
            </p>
            <Button onClick={() => router.push('/prompts')}>
              Go to Prompts
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Runs grouped by date */}
      {!isLoading && runs && runs.length > 0 && (
        <div className="space-y-8">
          {Object.entries(runsByDate || {}).map(([date, dateRuns]) => (
            <div key={date}>
              <h2 className="text-lg font-semibold mb-3 sticky top-0 bg-background py-2">
                {date}
              </h2>
              <div className="space-y-2">
                {dateRuns.map(run => renderRunCard(run))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Run Detail Modal */}
      <RunDetailModal
        runId={selectedRunId}
        open={!!selectedRunId}
        onOpenChange={(open) => !open && setSelectedRunId(null)}
        onViewPrompt={(promptId) => {
          setSelectedRunId(null)
          router.push(`/prompts?id=${promptId}`)
        }}
        onRerun={(run) => {
          setSelectedRunId(null)
          // Navigate to prompt with pre-filled variables
          router.push(`/prompts?id=${run.prompt_id}&rerun=${run.id}`)
        }}
      />
    </div>
  )
}
