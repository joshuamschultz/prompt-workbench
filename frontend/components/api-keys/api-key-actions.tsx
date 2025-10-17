"use client"

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { MoreVertical, TestTube, Star, Trash2, Loader2 } from 'lucide-react'
import { useTestAPIKey, useSetDefaultAPIKey, useDeleteAPIKey } from '@/lib/hooks/use-api-keys'
import type { APIKey } from '@/lib/api/api-keys'

interface APIKeyActionsProps {
  apiKey: APIKey
  onActionComplete?: () => void
}

/**
 * API Key Actions Component
 *
 * Dropdown menu with actions for an API key:
 * - Test Connection
 * - Set as Default
 * - Delete
 *
 * Includes confirmation dialog for destructive actions.
 *
 * @example
 * ```tsx
 * <APIKeyActions
 *   apiKey={apiKey}
 *   onActionComplete={() => console.log('Action completed')}
 * />
 * ```
 */
export function APIKeyActions({ apiKey, onActionComplete }: APIKeyActionsProps) {
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [isDropdownOpen, setIsDropdownOpen] = useState(false)

  const testAPIKey = useTestAPIKey()
  const setDefaultAPIKey = useSetDefaultAPIKey()
  const deleteAPIKey = useDeleteAPIKey()

  // Handle test connection
  const handleTestConnection = async () => {
    setIsDropdownOpen(false)
    await testAPIKey.mutateAsync(apiKey.id)
    if (onActionComplete) onActionComplete()
  }

  // Handle set as default
  const handleSetAsDefault = async () => {
    setIsDropdownOpen(false)
    await setDefaultAPIKey.mutate(apiKey.id)
    if (onActionComplete) onActionComplete()
  }

  // Handle delete
  const handleDelete = async () => {
    await deleteAPIKey.mutateAsync(apiKey.id)
    setShowDeleteDialog(false)
    if (onActionComplete) onActionComplete()
  }

  const isLoading = testAPIKey.isPending || setDefaultAPIKey.isPending || deleteAPIKey.isPending

  return (
    <>
      <DropdownMenu open={isDropdownOpen} onOpenChange={setIsDropdownOpen}>
        <DropdownMenuTrigger asChild>
          <Button variant="ghost" size="sm" disabled={isLoading}>
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <MoreVertical className="h-4 w-4" />
            )}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem onClick={handleTestConnection} disabled={!apiKey.is_active}>
            <TestTube className="h-4 w-4 mr-2" />
            Test Connection
          </DropdownMenuItem>
          <DropdownMenuItem
            onClick={handleSetAsDefault}
            disabled={apiKey.is_default || !apiKey.is_active}
          >
            <Star className="h-4 w-4 mr-2" />
            Set as Default
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            onClick={() => {
              setIsDropdownOpen(false)
              setShowDeleteDialog(true)
            }}
            className="text-destructive focus:text-destructive"
          >
            <Trash2 className="h-4 w-4 mr-2" />
            Delete
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      {/* Delete Confirmation Dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete API Key</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete <strong>{apiKey.name}</strong>?
              This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowDeleteDialog(false)}
              disabled={deleteAPIKey.isPending}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDelete}
              disabled={deleteAPIKey.isPending}
            >
              {deleteAPIKey.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Deleting...
                </>
              ) : (
                'Delete'
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}
