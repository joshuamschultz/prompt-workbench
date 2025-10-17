"use client"

import { useState } from 'react'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, CheckCircle2, XCircle, AlertCircle } from 'lucide-react'
import { useCreateAPIKey, useTestAPIKey } from '@/lib/hooks/use-api-keys'
import type { ModelProvider } from '@/lib/api/api-keys'

interface AddAPIKeyModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: () => void
}

type TestStatus = 'idle' | 'testing' | 'success' | 'error'

/**
 * Add API Key Modal Component
 *
 * Modal dialog for adding a new API key with:
 * - Provider selection (OpenAI, Anthropic, Google)
 * - Name and API key fields
 * - Test connection before saving
 * - Visual feedback for all states
 *
 * @example
 * ```tsx
 * <AddAPIKeyModal
 *   open={isOpen}
 *   onOpenChange={setIsOpen}
 *   onSuccess={() => console.log('API key added!')}
 * />
 * ```
 */
export function AddAPIKeyModal({
  open,
  onOpenChange,
  onSuccess
}: AddAPIKeyModalProps) {
  const [provider, setProvider] = useState<ModelProvider>('openai')
  const [name, setName] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [isDefault, setIsDefault] = useState(false)
  const [testStatus, setTestStatus] = useState<TestStatus>('idle')
  const [testMessage, setTestMessage] = useState('')
  const [tempKeyId, setTempKeyId] = useState<string | null>(null)

  const createAPIKey = useCreateAPIKey()
  const testAPIKey = useTestAPIKey()

  // Reset form
  const resetForm = () => {
    setProvider('openai')
    setName('')
    setApiKey('')
    setIsDefault(false)
    setTestStatus('idle')
    setTestMessage('')
    setTempKeyId(null)
  }

  // Handle close
  const handleClose = () => {
    resetForm()
    onOpenChange(false)
  }

  // Test connection
  const handleTestConnection = async () => {
    if (!provider || !apiKey) {
      setTestStatus('error')
      setTestMessage('Please fill in provider and API key')
      return
    }

    setTestStatus('testing')
    setTestMessage('')

    try {
      // Create a temporary API key to test
      const tempKey = await createAPIKey.mutateAsync({
        provider,
        name: name || `Temp ${provider} key`,
        api_key: apiKey,
        is_default: false
      })

      setTempKeyId(tempKey.id)

      // Test the connection
      const result = await testAPIKey.mutateAsync(tempKey.id)

      if (result.success) {
        setTestStatus('success')
        setTestMessage(result.message || 'Connection successful!')
      } else {
        setTestStatus('error')
        setTestMessage(result.message || 'Connection failed')
      }
    } catch (error: any) {
      setTestStatus('error')
      setTestMessage(error.response?.data?.detail || 'Failed to test connection')
    }
  }

  // Handle save
  const handleSave = async () => {
    if (!provider || !name || !apiKey) {
      setTestStatus('error')
      setTestMessage('Please fill in all required fields')
      return
    }

    try {
      // If we already tested and have a temp key, just update it
      // Otherwise create a new key
      if (tempKeyId && testStatus === 'success') {
        // The key already exists from testing, just close
        handleClose()
        if (onSuccess) onSuccess()
      } else {
        // Create new key
        await createAPIKey.mutateAsync({
          provider,
          name,
          api_key: apiKey,
          is_default: isDefault
        })

        handleClose()
        if (onSuccess) onSuccess()
      }
    } catch (error) {
      setTestStatus('error')
      setTestMessage('Failed to save API key')
    }
  }

  // Get provider display name and description
  const getProviderInfo = (provider: ModelProvider) => {
    switch (provider) {
      case 'openai':
        return {
          name: 'OpenAI',
          description: 'GPT-4, GPT-3.5 models',
          placeholder: 'sk-...'
        }
      case 'anthropic':
        return {
          name: 'Anthropic',
          description: 'Claude 3 models',
          placeholder: 'sk-ant-...'
        }
      case 'google':
        return {
          name: 'Google',
          description: 'Gemini models',
          placeholder: 'AIza...'
        }
    }
  }

  const providerInfo = getProviderInfo(provider)
  const isFormValid = provider && name && apiKey
  const canSave = isFormValid && testStatus === 'success'

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Add API Key</DialogTitle>
          <DialogDescription>
            Add a new API key to use with your prompts. Test the connection before saving.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Provider selection */}
          <div className="space-y-2">
            <Label htmlFor="provider">
              Provider <span className="text-destructive">*</span>
            </Label>
            <Select value={provider} onValueChange={(v) => setProvider(v as ModelProvider)}>
              <SelectTrigger id="provider">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="openai">
                  <div className="flex flex-col items-start">
                    <span className="font-medium">OpenAI</span>
                    <span className="text-xs text-muted-foreground">GPT-4, GPT-3.5</span>
                  </div>
                </SelectItem>
                <SelectItem value="anthropic">
                  <div className="flex flex-col items-start">
                    <span className="font-medium">Anthropic</span>
                    <span className="text-xs text-muted-foreground">Claude 3</span>
                  </div>
                </SelectItem>
                <SelectItem value="google">
                  <div className="flex flex-col items-start">
                    <span className="font-medium">Google</span>
                    <span className="text-xs text-muted-foreground">Gemini</span>
                  </div>
                </SelectItem>
              </SelectContent>
            </Select>
            <p className="text-xs text-muted-foreground">{providerInfo.description}</p>
          </div>

          {/* Name field */}
          <div className="space-y-2">
            <Label htmlFor="name">
              Name <span className="text-destructive">*</span>
            </Label>
            <Input
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={`My ${providerInfo.name} Key`}
              disabled={createAPIKey.isPending || testAPIKey.isPending}
            />
            <p className="text-xs text-muted-foreground">
              A friendly name to identify this key
            </p>
          </div>

          {/* API Key field */}
          <div className="space-y-2">
            <Label htmlFor="apiKey">
              API Key <span className="text-destructive">*</span>
            </Label>
            <Input
              id="apiKey"
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder={providerInfo.placeholder}
              disabled={createAPIKey.isPending || testAPIKey.isPending}
            />
            <p className="text-xs text-muted-foreground">
              Your API key will be encrypted before storage
            </p>
          </div>

          {/* Set as default checkbox */}
          <div className="flex items-center space-x-2">
            <input
              type="checkbox"
              id="isDefault"
              checked={isDefault}
              onChange={(e) => setIsDefault(e.target.checked)}
              className="h-4 w-4 rounded border-gray-300"
              disabled={createAPIKey.isPending || testAPIKey.isPending}
            />
            <Label htmlFor="isDefault" className="text-sm font-normal cursor-pointer">
              Set as default key for {providerInfo.name}
            </Label>
          </div>

          {/* Test status message */}
          {testStatus !== 'idle' && (
            <Alert variant={testStatus === 'error' ? 'destructive' : 'default'}>
              <div className="flex items-start gap-2">
                {testStatus === 'testing' && (
                  <Loader2 className="h-4 w-4 animate-spin mt-0.5" />
                )}
                {testStatus === 'success' && (
                  <CheckCircle2 className="h-4 w-4 text-green-600 mt-0.5" />
                )}
                {testStatus === 'error' && (
                  <XCircle className="h-4 w-4 mt-0.5" />
                )}
                <AlertDescription className="flex-1">
                  {testStatus === 'testing' ? 'Testing connection...' : testMessage}
                </AlertDescription>
              </div>
            </Alert>
          )}

          {/* Action buttons */}
          <div className="flex gap-2 pt-2">
            <Button
              type="button"
              variant="outline"
              onClick={handleTestConnection}
              disabled={
                !isFormValid ||
                createAPIKey.isPending ||
                testAPIKey.isPending ||
                testStatus === 'success'
              }
              className="flex-1"
            >
              {testAPIKey.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Testing...
                </>
              ) : testStatus === 'success' ? (
                <>
                  <CheckCircle2 className="h-4 w-4 mr-2" />
                  Tested
                </>
              ) : (
                'Test Connection'
              )}
            </Button>
            <Button
              type="button"
              onClick={handleSave}
              disabled={!canSave || createAPIKey.isPending}
              className="flex-1"
            >
              {createAPIKey.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Saving...
                </>
              ) : (
                'Save'
              )}
            </Button>
          </div>

          <Button
            type="button"
            variant="ghost"
            onClick={handleClose}
            disabled={createAPIKey.isPending || testAPIKey.isPending}
            className="w-full"
          >
            Cancel
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
