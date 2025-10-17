"use client"

import { useState } from 'react'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { VariableForm } from '@/components/prompts/variable-form'
import { StreamingOutput } from '@/components/prompts/streaming-output'
import { hasVariables } from '@/lib/utils/variable-extraction'
import { getRunStreamUrl, type CreateRunRequest } from '@/lib/api/runs'
import type { Prompt } from '@/lib/api/prompts'
import type { ModelProvider } from '@/lib/api/api-keys'

interface PromptRunModalProps {
  prompt: Prompt | null
  open: boolean
  onOpenChange: (open: boolean) => void
  onComplete?: () => void
}

type RunState = 'form' | 'running' | 'completed'

/**
 * Prompt Run Modal Component
 *
 * Handles the complete prompt execution flow:
 * 1. Shows variable form if prompt has variables
 * 2. Streams LLM response
 * 3. Shows completion status
 *
 * @example
 * ```tsx
 * <PromptRunModal
 *   prompt={selectedPrompt}
 *   open={isOpen}
 *   onOpenChange={setIsOpen}
 *   onComplete={() => console.log('Run completed!')}
 * />
 * ```
 */
export function PromptRunModal({
  prompt,
  open,
  onOpenChange,
  onComplete
}: PromptRunModalProps) {
  const [runState, setRunState] = useState<RunState>('form')
  const [streamUrl, setStreamUrl] = useState<string>('')
  const [runConfig, setRunConfig] = useState<CreateRunRequest | null>(null)

  // Reset state when modal closes or prompt changes
  const handleOpenChange = (newOpen: boolean) => {
    if (!newOpen) {
      setRunState('form')
      setStreamUrl('')
      setRunConfig(null)
    }
    onOpenChange(newOpen)
  }

  // Handle variable form submission
  const handleFormSubmit = (variables: Record<string, string>) => {
    if (!prompt) return

    // For now, use default provider and model
    // In production, user would select these
    const config: CreateRunRequest = {
      provider: 'openai' as ModelProvider,
      model: 'gpt-3.5-turbo',
      variables,
      temperature: 0.7,
      max_tokens: 2000
    }

    setRunConfig(config)

    // Build stream URL
    const url = getRunStreamUrl(prompt.id, config)
    setStreamUrl(url)

    // Move to running state
    setRunState('running')
  }

  // Handle run completion
  const handleRunComplete = () => {
    setRunState('completed')
    if (onComplete) {
      onComplete()
    }
  }

  // Handle re-run
  const handleRerun = () => {
    setRunState('form')
    setStreamUrl('')
  }

  if (!prompt) return null

  const promptHasVariables = hasVariables(prompt.content)

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{prompt.name}</DialogTitle>
          <DialogDescription>
            {runState === 'form' && 'Fill in the variables to run this prompt'}
            {runState === 'running' && 'Running prompt...'}
            {runState === 'completed' && 'Run completed'}
          </DialogDescription>
        </DialogHeader>

        <div className="py-4">
          {/* Variable Form */}
          {runState === 'form' && (
            <VariableForm
              content={prompt.content}
              initialValues={{}}
              onSubmit={handleFormSubmit}
              onCancel={() => onOpenChange(false)}
              submitText="Run Prompt"
            />
          )}

          {/* Streaming Output */}
          {runState !== 'form' && streamUrl && (
            <StreamingOutput
              streamUrl={streamUrl}
              onComplete={handleRunComplete}
              onRerun={handleRerun}
              showRerun={runState === 'completed'}
            />
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}
