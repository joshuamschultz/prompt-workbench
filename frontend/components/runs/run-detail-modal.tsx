"use client"

import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Copy, RefreshCw, ExternalLink, CheckCircle2, XCircle, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { useRun } from '@/lib/hooks/use-runs'
import type { Run } from '@/lib/api/runs'
import 'highlight.js/styles/github-dark.css'

interface RunDetailModalProps {
  runId: string | null
  open: boolean
  onOpenChange: (open: boolean) => void
  onRerun?: (run: Run) => void
  onViewPrompt?: (promptId: string) => void
}

/**
 * Run Detail Modal Component
 *
 * Displays detailed information about a prompt execution run:
 * - Full prompt template and variables
 * - Response with markdown rendering
 * - Metadata (provider, model, tokens, cost, duration)
 * - Actions (copy, re-run, view prompt)
 *
 * @example
 * ```tsx
 * <RunDetailModal
 *   runId={selectedRunId}
 *   open={isOpen}
 *   onOpenChange={setIsOpen}
 *   onRerun={(run) => console.log('Re-run with', run.variables)}
 *   onViewPrompt={(id) => router.push(`/prompts/${id}`)}
 * />
 * ```
 */
export function RunDetailModal({
  runId,
  open,
  onOpenChange,
  onRerun,
  onViewPrompt
}: RunDetailModalProps) {
  const { data: run, isLoading } = useRun(runId || '')

  // Copy response to clipboard
  const handleCopyResponse = async () => {
    if (!run?.response_text) return

    try {
      await navigator.clipboard.writeText(run.response_text)
      toast.success('Response copied to clipboard')
    } catch (err) {
      toast.error('Failed to copy response')
    }
  }

  // Copy prompt to clipboard
  const handleCopyPrompt = async () => {
    if (!run?.prompt_text) return

    try {
      await navigator.clipboard.writeText(run.prompt_text)
      toast.success('Prompt copied to clipboard')
    } catch (err) {
      toast.error('Failed to copy prompt')
    }
  }

  // Render status badge
  const renderStatusBadge = (status: string) => {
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

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Run Details</DialogTitle>
          <DialogDescription>
            {run && (
              <div className="flex items-center gap-2 mt-2">
                <span>Run ID: {run.id}</span>
                {renderStatusBadge(run.status)}
              </div>
            )}
          </DialogDescription>
        </DialogHeader>

        {isLoading && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        )}

        {run && (
          <div className="space-y-6">
            {/* Metadata Card */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Metadata</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-muted-foreground text-xs">Provider</p>
                    <p className="font-medium capitalize">{run.provider}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground text-xs">Model</p>
                    <p className="font-medium">{run.model}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground text-xs">Created</p>
                    <p className="font-medium">
                      {new Date(run.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground text-xs">Status</p>
                    <div className="mt-1">{renderStatusBadge(run.status)}</div>
                  </div>
                </div>

                {run.status === 'completed' && run.total_tokens && (
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm mt-4 pt-4 border-t">
                    <div>
                      <p className="text-muted-foreground text-xs">Total Tokens</p>
                      <p className="font-medium">{run.total_tokens.toLocaleString()}</p>
                      <p className="text-xs text-muted-foreground">
                        {run.prompt_tokens} + {run.completion_tokens}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground text-xs">Cost</p>
                      <p className="font-medium">${run.cost?.toFixed(4)}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground text-xs">Duration</p>
                      <p className="font-medium">
                        {run.duration_ms && run.duration_ms < 1000
                          ? `${run.duration_ms}ms`
                          : `${((run.duration_ms || 0) / 1000).toFixed(1)}s`}
                      </p>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Variables Card */}
            {Object.keys(run.variables).length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Variables</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {Object.entries(run.variables).map(([key, value]) => (
                      <div key={key} className="space-y-1">
                        <p className="text-xs text-muted-foreground font-medium">{key}</p>
                        <p className="text-sm bg-muted px-2 py-1 rounded">{value}</p>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Prompt Card */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">Prompt</CardTitle>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={handleCopyPrompt}
                  >
                    <Copy className="h-3 w-3 mr-1" />
                    Copy
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <pre className="bg-muted p-3 rounded-md text-sm overflow-x-auto whitespace-pre-wrap">
                  {run.prompt_text}
                </pre>
              </CardContent>
            </Card>

            {/* Response Card */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">Response</CardTitle>
                  {run.response_text && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={handleCopyResponse}
                    >
                      <Copy className="h-3 w-3 mr-1" />
                      Copy
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                {run.response_text ? (
                  <div className="prose prose-sm dark:prose-invert max-w-none">
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      rehypePlugins={[rehypeHighlight]}
                      components={{
                        code: ({ node, inline, className, children, ...props }: any) => {
                          return inline ? (
                            <code className="bg-muted px-1 py-0.5 rounded text-xs" {...props}>
                              {children}
                            </code>
                          ) : (
                            <code className={className} {...props}>
                              {children}
                            </code>
                          )
                        }
                      }}
                    >
                      {run.response_text}
                    </ReactMarkdown>
                  </div>
                ) : run.status === 'failed' ? (
                  <div className="text-sm text-destructive">
                    <p className="font-medium">Error: {run.error_message}</p>
                    {run.error_code && (
                      <p className="text-xs mt-1">Code: {run.error_code}</p>
                    )}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No response yet</p>
                )}
              </CardContent>
            </Card>

            {/* Actions */}
            <div className="flex gap-2 justify-end">
              {run.prompt_id && onViewPrompt && (
                <Button
                  variant="outline"
                  onClick={() => onViewPrompt(run.prompt_id!)}
                >
                  <ExternalLink className="h-4 w-4 mr-2" />
                  View Prompt
                </Button>
              )}
              {onRerun && run.status === 'completed' && (
                <Button onClick={() => onRerun(run)}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Re-run
                </Button>
              )}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
