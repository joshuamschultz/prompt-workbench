"use client"

import { useState, useEffect, useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Copy, RefreshCw, Loader2, CheckCircle2, XCircle, AlertCircle } from 'lucide-react'
import { toast } from 'sonner'
import 'highlight.js/styles/github-dark.css'

interface StreamingOutputProps {
  /** The SSE endpoint URL to stream from */
  streamUrl: string
  /** Callback when streaming completes successfully */
  onComplete?: (metadata: RunMetadata) => void
  /** Callback when streaming encounters an error */
  onError?: (error: string) => void
  /** Callback when user clicks re-run button */
  onRerun?: () => void
  /** Whether to show the re-run button */
  showRerun?: boolean
}

interface RunMetadata {
  run_id: string
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  cost: number
  duration_ms: number
}

type StreamStatus = 'connecting' | 'streaming' | 'completed' | 'error'

/**
 * Streaming Output Component
 *
 * Displays streaming LLM responses via Server-Sent Events (SSE).
 *
 * Features:
 * - Real-time streaming with EventSource API
 * - Markdown rendering with syntax highlighting
 * - Auto-scroll to bottom during streaming
 * - Copy to clipboard
 * - Display metadata (tokens, cost, duration)
 * - Error handling with retry option
 * - Loading and completed states
 *
 * SSE Event Format Expected:
 * - event: start - {"run_id": "uuid", "status": "running"}
 * - event: chunk - {"text": "Hello"}
 * - event: end - {"run_id": "uuid", "status": "completed", "metadata": {...}}
 * - event: error - {"message": "Error description"}
 *
 * @example
 * ```tsx
 * <StreamingOutput
 *   streamUrl="/api/v1/runs/prompts/123/run"
 *   onComplete={(metadata) => console.log("Done!", metadata)}
 *   onRerun={() => console.log("Re-run clicked")}
 *   showRerun={true}
 * />
 * ```
 */
export function StreamingOutput({
  streamUrl,
  onComplete,
  onError,
  onRerun,
  showRerun = false
}: StreamingOutputProps) {
  const [status, setStatus] = useState<StreamStatus>('connecting')
  const [output, setOutput] = useState<string>('')
  const [metadata, setMetadata] = useState<RunMetadata | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [runId, setRunId] = useState<string | null>(null)

  const outputRef = useRef<HTMLDivElement>(null)
  const eventSourceRef = useRef<EventSource | null>(null)

  // Auto-scroll to bottom during streaming
  useEffect(() => {
    if (status === 'streaming' && outputRef.current) {
      outputRef.current.scrollTop = outputRef.current.scrollHeight
    }
  }, [output, status])

  // Connect to SSE stream
  useEffect(() => {
    // Create EventSource connection
    const eventSource = new EventSource(streamUrl)
    eventSourceRef.current = eventSource

    // Handle connection open
    eventSource.onopen = () => {
      setStatus('connecting')
    }

    // Handle 'start' event
    eventSource.addEventListener('start', (e) => {
      const data = JSON.parse(e.data)
      setRunId(data.run_id)
      setStatus('streaming')
      setOutput('')
      setError(null)
    })

    // Handle 'chunk' event
    eventSource.addEventListener('chunk', (e) => {
      const data = JSON.parse(e.data)
      setOutput(prev => prev + data.text)
    })

    // Handle 'end' event
    eventSource.addEventListener('end', (e) => {
      const data = JSON.parse(e.data)
      setStatus('completed')
      setMetadata(data.metadata)
      eventSource.close()

      if (onComplete) {
        onComplete(data.metadata)
      }
    })

    // Handle 'error' event
    eventSource.addEventListener('error', (e: any) => {
      // Check if it's a server error event (has data)
      if (e.data) {
        try {
          const data = JSON.parse(e.data)
          const errorMsg = data.message || 'An error occurred'
          setError(errorMsg)
          setStatus('error')
          eventSource.close()

          if (onError) {
            onError(errorMsg)
          }
        } catch (parseError) {
          // Connection error (no data)
          setError('Connection error. Please try again.')
          setStatus('error')
          eventSource.close()
        }
      } else {
        // Generic connection error
        setError('Connection error. Please try again.')
        setStatus('error')
        eventSource.close()
      }
    })

    // Cleanup on unmount
    return () => {
      if (eventSource.readyState !== EventSource.CLOSED) {
        eventSource.close()
      }
    }
  }, [streamUrl, onComplete, onError])

  // Copy output to clipboard
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(output)
      toast.success('Copied to clipboard')
    } catch (err) {
      toast.error('Failed to copy')
    }
  }

  // Render status badge
  const renderStatusBadge = () => {
    switch (status) {
      case 'connecting':
        return (
          <Badge variant="outline" className="gap-1">
            <Loader2 className="h-3 w-3 animate-spin" />
            Connecting...
          </Badge>
        )
      case 'streaming':
        return (
          <Badge className="gap-1">
            <Loader2 className="h-3 w-3 animate-spin" />
            Streaming...
          </Badge>
        )
      case 'completed':
        return (
          <Badge variant="default" className="gap-1 bg-green-600">
            <CheckCircle2 className="h-3 w-3" />
            Completed
          </Badge>
        )
      case 'error':
        return (
          <Badge variant="destructive" className="gap-1">
            <XCircle className="h-3 w-3" />
            Error
          </Badge>
        )
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div>
            <CardTitle>Response</CardTitle>
            {runId && (
              <CardDescription className="text-xs mt-1">
                Run ID: {runId}
              </CardDescription>
            )}
          </div>
          {renderStatusBadge()}
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Error message */}
        {status === 'error' && error && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            <div className="flex items-start gap-2">
              <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="font-medium">Error</p>
                <p className="text-xs mt-1">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Output display */}
        <div
          ref={outputRef}
          className="min-h-[300px] max-h-[600px] overflow-y-auto rounded-md border bg-muted/30 p-4"
        >
          {output ? (
            <div className="prose prose-sm dark:prose-invert max-w-none">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeHighlight]}
                components={{
                  // Custom code block styling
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
                {output}
              </ReactMarkdown>
            </div>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-muted-foreground">
              {status === 'connecting' && (
                <div className="text-center space-y-2">
                  <Loader2 className="h-8 w-8 animate-spin mx-auto" />
                  <p className="text-sm">Connecting to stream...</p>
                </div>
              )}
              {status === 'error' && (
                <div className="text-center space-y-2">
                  <XCircle className="h-8 w-8 mx-auto text-destructive" />
                  <p className="text-sm">No output to display</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Metadata display */}
        {metadata && status === 'completed' && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-3 rounded-md bg-muted/50 text-sm">
            <div>
              <p className="text-muted-foreground text-xs">Tokens</p>
              <p className="font-medium">{metadata.total_tokens.toLocaleString()}</p>
              <p className="text-xs text-muted-foreground">
                {metadata.prompt_tokens} + {metadata.completion_tokens}
              </p>
            </div>
            <div>
              <p className="text-muted-foreground text-xs">Cost</p>
              <p className="font-medium">${metadata.cost.toFixed(4)}</p>
            </div>
            <div>
              <p className="text-muted-foreground text-xs">Duration</p>
              <p className="font-medium">
                {metadata.duration_ms < 1000
                  ? `${metadata.duration_ms}ms`
                  : `${(metadata.duration_ms / 1000).toFixed(1)}s`}
              </p>
            </div>
            <div className="flex items-end">
              <Button
                size="sm"
                variant="outline"
                onClick={handleCopy}
                className="w-full"
                disabled={!output}
              >
                <Copy className="h-3 w-3 mr-1" />
                Copy
              </Button>
            </div>
          </div>
        )}

        {/* Action buttons */}
        <div className="flex gap-2">
          {status === 'completed' && output && (
            <Button size="sm" variant="outline" onClick={handleCopy}>
              <Copy className="h-4 w-4 mr-2" />
              Copy Response
            </Button>
          )}
          {showRerun && onRerun && (status === 'completed' || status === 'error') && (
            <Button size="sm" onClick={onRerun}>
              <RefreshCw className="h-4 w-4 mr-2" />
              Re-run
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
