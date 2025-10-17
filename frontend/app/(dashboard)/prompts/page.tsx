'use client'

import { useState } from 'react'
import { usePrompts } from '@/lib/hooks/use-prompts'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Loader2, Plus, Search } from 'lucide-react'
import { PromptEditorModal } from '@/components/prompts/prompt-editor-modal'
import { PromptCard } from '@/components/prompts/prompt-card'
import { PromptRunModal } from '@/components/prompts/prompt-run-modal'
import type { Prompt } from '@/lib/api/prompts'

export default function PromptsPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [isEditorOpen, setIsEditorOpen] = useState(false)
  const [isRunModalOpen, setIsRunModalOpen] = useState(false)
  const [selectedPrompt, setSelectedPrompt] = useState<Prompt | null>(null)
  const [editorMode, setEditorMode] = useState<'create' | 'edit'>('create')

  const { data, isLoading, error } = usePrompts({
    search: debouncedSearch || undefined,
    limit: 50,
    offset: 0,
  })

  // Debounce search input
  const handleSearch = (value: string) => {
    setSearchQuery(value)
    const timer = setTimeout(() => {
      setDebouncedSearch(value)
    }, 300)
    return () => clearTimeout(timer)
  }

  const handleCreateNew = () => {
    setSelectedPrompt(null)
    setEditorMode('create')
    setIsEditorOpen(true)
  }

  const handleEdit = (prompt: Prompt) => {
    setSelectedPrompt(prompt)
    setEditorMode('edit')
    setIsEditorOpen(true)
  }

  const handleCardClick = (prompt: Prompt) => {
    // For now, clicking a card opens edit mode
    // In the future, this could open a detail view
    handleEdit(prompt)
  }

  const handleRun = (prompt: Prompt) => {
    setSelectedPrompt(prompt)
    setIsRunModalOpen(true)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">My Prompts</h2>
          <p className="text-muted-foreground">
            Manage and organize your AI prompts
          </p>
        </div>
        <Button onClick={handleCreateNew}>
          <Plus className="mr-2 h-4 w-4" />
          New Prompt
        </Button>
      </div>

      {/* Search Bar */}
      <div className="relative">
        <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search prompts..."
          value={searchQuery}
          onChange={(e) => handleSearch(e.target.value)}
          className="pl-10"
        />
      </div>

      {/* Content */}
      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      ) : error ? (
        <div className="rounded-lg border border-destructive bg-destructive/10 p-4">
          <p className="text-sm text-destructive">
            Failed to load prompts. Please try again.
          </p>
        </div>
      ) : !data || data.prompts.length === 0 ? (
        <div className="rounded-lg border border-dashed p-12 text-center">
          <div className="mx-auto flex max-w-[420px] flex-col items-center justify-center text-center">
            <h3 className="mt-4 text-lg font-semibold">No prompts yet</h3>
            <p className="mb-4 mt-2 text-sm text-muted-foreground">
              You haven't created any prompts yet. Get started by creating your first prompt.
            </p>
            <Button onClick={handleCreateNew}>
              <Plus className="mr-2 h-4 w-4" />
              Create Your First Prompt
            </Button>
          </div>
        </div>
      ) : (
        <div>
          <div className="mb-4 text-sm text-muted-foreground">
            {data.total} {data.total === 1 ? 'prompt' : 'prompts'} found
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {data.prompts.map((prompt) => (
              <PromptCard
                key={prompt.id}
                prompt={prompt}
                onEdit={handleEdit}
                onClick={handleCardClick}
                onRun={handleRun}
              />
            ))}
          </div>
        </div>
      )}

      {/* Editor Modal */}
      <PromptEditorModal
        open={isEditorOpen}
        onOpenChange={setIsEditorOpen}
        prompt={selectedPrompt}
        mode={editorMode}
      />

      {/* Run Modal */}
      <PromptRunModal
        prompt={selectedPrompt}
        open={isRunModalOpen}
        onOpenChange={setIsRunModalOpen}
        onComplete={() => {
          // Optionally navigate to runs page
          console.log('Run completed')
        }}
      />
    </div>
  )
}
