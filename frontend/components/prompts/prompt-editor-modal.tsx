

"use client"

import { useState, useEffect } from "react"
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { X } from "lucide-react"
import { useCreatePrompt, useUpdatePrompt, useTags } from "@/lib/hooks/use-prompts"
import { extractVariables } from "@/lib/utils/variable-highlight"
import type { Prompt } from "@/lib/api/prompts"

interface PromptEditorModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  prompt?: Prompt | null
  mode?: "create" | "edit"
}

export function PromptEditorModal({ open, onOpenChange, prompt, mode = "create" }: PromptEditorModalProps) {
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const [content, setContent] = useState("")
  const [tagInput, setTagInput] = useState("")
  const [tags, setTags] = useState<string[]>([])
  const [detectedVariables, setDetectedVariables] = useState<string[]>([])

  const createPrompt = useCreatePrompt()
  const updatePrompt = useUpdatePrompt()
  const { data: existingTags } = useTags()

  // Initialize form with existing prompt data
  useEffect(() => {
    if (prompt && mode === "edit") {
      setName(prompt.name)
      setDescription(prompt.description || "")
      setContent(prompt.content)
      setTags(prompt.tags)
      setDetectedVariables(prompt.variables)
    } else {
      // Reset form for create mode
      setName("")
      setDescription("")
      setContent("")
      setTags([])
      setDetectedVariables([])
    }
  }, [prompt, mode, open])

  // Detect variables in content
  useEffect(() => {
    const variables = extractVariables(content)
    setDetectedVariables(variables)
  }, [content])

  const handleAddTag = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && tagInput.trim()) {
      e.preventDefault()
      const normalizedTag = tagInput.trim().toLowerCase()
      if (!tags.includes(normalizedTag) && tags.length < 20) {
        setTags([...tags, normalizedTag])
        setTagInput("")
      }
    }
  }

  const handleRemoveTag = (tagToRemove: string) => {
    setTags(tags.filter(tag => tag !== tagToRemove))
  }

  const handleSave = async () => {
    if (!name.trim() || !content.trim()) {
      return
    }

    const data = {
      name: name.trim(),
      description: description.trim() || undefined,
      content: content.trim(),
      tags,
    }

    try {
      if (mode === "edit" && prompt) {
        console.log('Updating prompt:', prompt.id, data)
        await updatePrompt.mutateAsync({ id: prompt.id, data })
      } else {
        console.log('Creating prompt:', data)
        await createPrompt.mutateAsync(data)
      }

      onOpenChange(false)
    } catch (error) {
      console.error('Save error:', error)
      // Don't close modal if there's an error
    }
  }

  const handleCancel = () => {
    const hasChanges = mode === "create"
      ? name || description || content || tags.length > 0
      : name !== prompt?.name ||
        description !== (prompt?.description || "") ||
        content !== prompt?.content ||
        JSON.stringify(tags) !== JSON.stringify(prompt?.tags)

    if (hasChanges && !confirm("You have unsaved changes. Are you sure you want to close?")) {
      return
    }

    onOpenChange(false)
  }

  const isValid = name.trim() && content.trim()
  const isSaving = createPrompt.isPending || updatePrompt.isPending

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{mode === "edit" ? "Edit Prompt" : "Create New Prompt"}</DialogTitle>
          <DialogDescription>
            {mode === "edit"
              ? `Edit your prompt. Version ${prompt?.version || 1}`
              : "Create a new prompt with variables using {{variable}} syntax."}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Name */}
          <div className="space-y-2">
            <Label htmlFor="name">Name *</Label>
            <Input
              id="name"
              placeholder="e.g., Blog Post Generator"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={255}
            />
          </div>

          {/* Description */}
          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="Brief description of what this prompt does..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={2}
            />
          </div>

          {/* Content */}
          <div className="space-y-2">
            <Label htmlFor="content">Prompt Content *</Label>
            <Textarea
              id="content"
              placeholder="Write your prompt here. Use {{variable}} syntax for dynamic values..."
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={10}
              className="font-mono text-sm"
            />
          </div>

          {/* Variables Preview */}
          {detectedVariables.length > 0 && (
            <div className="space-y-2 p-3 bg-muted rounded-md">
              <Label className="text-sm font-semibold">Detected Variables</Label>
              <div className="flex flex-wrap gap-2">
                {detectedVariables.map((variable) => (
                  <Badge key={variable} variant="secondary">
                    {variable}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Tags */}
          <div className="space-y-2">
            <Label htmlFor="tags">Tags</Label>
            <Input
              id="tags"
              placeholder="Type and press Enter to add tags..."
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onKeyDown={handleAddTag}
              maxLength={30}
            />
            {tags.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-2">
                {tags.map((tag) => (
                  <Badge key={tag} variant="outline" className="pl-2 pr-1">
                    {tag}
                    <button
                      onClick={() => handleRemoveTag(tag)}
                      className="ml-1 hover:bg-muted rounded-full p-0.5"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </Badge>
                ))}
              </div>
            )}
            {tags.length >= 20 && (
              <p className="text-sm text-muted-foreground">Maximum 20 tags reached</p>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex justify-end gap-2 pt-4 border-t">
          <Button variant="outline" onClick={handleCancel} disabled={isSaving}>
            Cancel
          </Button>
          <Button onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving ? "Saving..." : mode === "edit" ? "Update Prompt" : "Create Prompt"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
