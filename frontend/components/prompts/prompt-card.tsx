"use client"

import { useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Edit, Copy, Trash2, MoreHorizontal, Play } from "lucide-react"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { useDeletePrompt, useDuplicatePrompt } from "@/lib/hooks/use-prompts"
import type { Prompt } from "@/lib/api/prompts"
import { formatDistanceToNow } from "date-fns"

interface PromptCardProps {
  prompt: Prompt
  onEdit: (prompt: Prompt) => void
  onClick?: (prompt: Prompt) => void
  onRun?: (prompt: Prompt) => void
}

export function PromptCard({ prompt, onEdit, onClick, onRun }: PromptCardProps) {
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)
  const deletePrompt = useDeletePrompt()
  const duplicatePrompt = useDuplicatePrompt()

  const handleEdit = (e: React.MouseEvent) => {
    e.stopPropagation()
    onEdit(prompt)
  }

  const handleDuplicate = async (e: React.MouseEvent) => {
    e.stopPropagation()
    await duplicatePrompt.mutateAsync(prompt.id)
  }

  const handleDelete = async (e: React.MouseEvent) => {
    e.stopPropagation()
    if (showDeleteConfirm) {
      await deletePrompt.mutateAsync(prompt.id)
      setShowDeleteConfirm(false)
    } else {
      setShowDeleteConfirm(true)
      setTimeout(() => setShowDeleteConfirm(false), 3000)
    }
  }

  const handleCardClick = () => {
    if (onClick) {
      onClick(prompt)
    }
  }

  const handleRun = (e: React.MouseEvent) => {
    e.stopPropagation()
    if (onRun) {
      onRun(prompt)
    }
  }

  const timeAgo = formatDistanceToNow(new Date(prompt.updated_at), { addSuffix: true })
  const visibleTags = prompt.tags.slice(0, 3)
  const remainingTags = prompt.tags.length - 3

  return (
    <Card
      className="hover:shadow-md transition-shadow cursor-pointer group"
      onClick={handleCardClick}
    >
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <CardTitle className="line-clamp-2 text-lg">{prompt.name}</CardTitle>
            {prompt.description && (
              <CardDescription className="line-clamp-3 mt-1.5">
                {prompt.description}
              </CardDescription>
            )}
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild onClick={(e) => e.stopPropagation()}>
              <Button
                variant="ghost"
                size="sm"
                className="h-8 w-8 p-0 opacity-60 group-hover:opacity-100 transition-opacity hover:bg-accent"
              >
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48">
              <DropdownMenuItem onClick={handleEdit}>
                <Edit className="h-4 w-4 mr-2" />
                Edit
              </DropdownMenuItem>
              <DropdownMenuItem onClick={handleDuplicate}>
                <Copy className="h-4 w-4 mr-2" />
                Duplicate
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={handleDelete}
                className={showDeleteConfirm ? "bg-destructive text-destructive-foreground" : "text-destructive"}
              >
                <Trash2 className="h-4 w-4 mr-2" />
                {showDeleteConfirm ? "Click again to confirm" : "Delete"}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {/* Tags */}
        {prompt.tags.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {visibleTags.map((tag) => (
              <Badge key={tag} variant="secondary" className="text-xs">
                {tag}
              </Badge>
            ))}
            {remainingTags > 0 && (
              <Badge variant="outline" className="text-xs">
                +{remainingTags} more
              </Badge>
            )}
          </div>
        )}

        {/* Variables & Time */}
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          {prompt.variables.length > 0 && (
            <div className="flex items-center gap-1.5">
              <span className="font-medium">{prompt.variables.length} variable{prompt.variables.length !== 1 ? 's' : ''}</span>
              <span>·</span>
              <span className="truncate">{prompt.variables.join(", ")}</span>
            </div>
          )}
          <span className="ml-auto">{timeAgo}</span>
        </div>

        {/* Run button */}
        {onRun && (
          <Button
            size="sm"
            className="w-full"
            onClick={handleRun}
          >
            <Play className="h-4 w-4 mr-2" />
            Run Prompt
          </Button>
        )}
      </CardContent>
    </Card>
  )
}
