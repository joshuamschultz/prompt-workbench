"use client"

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Plus, Key, CheckCircle2, XCircle, AlertCircle } from 'lucide-react'
import { useAPIKeys } from '@/lib/hooks/use-api-keys'
import { AddAPIKeyModal } from '@/components/api-keys/add-api-key-modal'
import { APIKeyActions } from '@/components/api-keys/api-key-actions'
import type { APIKey, ModelProvider } from '@/lib/api/api-keys'

/**
 * API Keys Settings Page
 *
 * Manage API keys for different LLM providers.
 * Grouped by provider with connection status indicators.
 */
export default function APIKeysPage() {
  const [showAddModal, setShowAddModal] = useState(false)
  const { data: apiKeys, isLoading, refetch } = useAPIKeys({ is_active: true })

  // Group API keys by provider
  const groupedKeys: Record<ModelProvider, APIKey[]> = {
    openai: [],
    anthropic: [],
    google: []
  }

  apiKeys?.forEach(key => {
    groupedKeys[key.provider].push(key)
  })

  // Get provider display information
  const getProviderInfo = (provider: ModelProvider) => {
    switch (provider) {
      case 'openai':
        return {
          name: 'OpenAI',
          description: 'GPT-4, GPT-3.5 Turbo',
          color: 'text-green-600 dark:text-green-400',
          logo: '🤖'
        }
      case 'anthropic':
        return {
          name: 'Anthropic',
          description: 'Claude 3 Opus, Sonnet, Haiku',
          color: 'text-orange-600 dark:text-orange-400',
          logo: '🧠'
        }
      case 'google':
        return {
          name: 'Google',
          description: 'Gemini Pro',
          color: 'text-blue-600 dark:text-blue-400',
          logo: '✨'
        }
    }
  }

  // Render connection status badge
  const renderStatusBadge = (status: string | null) => {
    switch (status) {
      case 'active':
        return (
          <Badge variant="default" className="gap-1 bg-green-600">
            <CheckCircle2 className="h-3 w-3" />
            Active
          </Badge>
        )
      case 'error':
        return (
          <Badge variant="destructive" className="gap-1">
            <XCircle className="h-3 w-3" />
            Error
          </Badge>
        )
      case 'untested':
      default:
        return (
          <Badge variant="outline" className="gap-1">
            <AlertCircle className="h-3 w-3" />
            Untested
          </Badge>
        )
    }
  }

  // Render provider section
  const renderProviderSection = (provider: ModelProvider) => {
    const keys = groupedKeys[provider]
    const providerInfo = getProviderInfo(provider)
    const hasKeys = keys.length > 0

    return (
      <Card key={provider}>
        <CardHeader>
          <div className="flex items-start justify-between">
            <div className="flex items-start gap-3">
              <div className="text-3xl">{providerInfo.logo}</div>
              <div>
                <CardTitle className={providerInfo.color}>
                  {providerInfo.name}
                </CardTitle>
                <CardDescription>{providerInfo.description}</CardDescription>
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {hasKeys ? (
            <div className="space-y-3">
              {keys.map(key => (
                <div
                  key={key.id}
                  className="flex items-center justify-between p-3 rounded-lg border bg-card"
                >
                  <div className="flex items-center gap-3 flex-1">
                    <Key className="h-4 w-4 text-muted-foreground" />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="font-medium text-sm">{key.name}</p>
                        {key.is_default && (
                          <Badge variant="secondary" className="text-xs">
                            Default
                          </Badge>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground font-mono">
                        {key.masked_key}
                      </p>
                      {key.last_tested_at && (
                        <p className="text-xs text-muted-foreground mt-1">
                          Last tested: {new Date(key.last_tested_at).toLocaleDateString()}
                        </p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {renderStatusBadge(key.connection_status)}
                      <APIKeyActions
                        apiKey={key}
                        onActionComplete={() => refetch()}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <Key className="h-12 w-12 mx-auto mb-3 opacity-20" />
              <p className="text-sm">No API keys added for {providerInfo.name}</p>
              <p className="text-xs mt-1">
                Add a key to use {providerInfo.name} models
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="container max-w-4xl py-8">
      {/* Header */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">API Keys</h1>
          <p className="text-muted-foreground">
            Manage your API keys for different LLM providers. Keys are encrypted and stored securely.
          </p>
        </div>
        <Button onClick={() => setShowAddModal(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Add API Key
        </Button>
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="space-y-4">
          {['openai', 'anthropic', 'google'].map(provider => (
            <Card key={provider}>
              <CardHeader>
                <div className="h-6 w-32 bg-muted animate-pulse rounded" />
              </CardHeader>
              <CardContent>
                <div className="h-20 bg-muted animate-pulse rounded" />
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Provider sections */}
      {!isLoading && (
        <div className="space-y-4">
          {renderProviderSection('openai')}
          {renderProviderSection('anthropic')}
          {renderProviderSection('google')}
        </div>
      )}

      {/* Info card */}
      <Card className="mt-8">
        <CardHeader>
          <CardTitle className="text-base">About API Keys</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground space-y-2">
          <p>
            • API keys are encrypted using AES-256 encryption before being stored in the database.
          </p>
          <p>
            • You can set one default key per provider, which will be used automatically for new prompts.
          </p>
          <p>
            • Test your keys to verify they're working correctly. Connection status is updated after each test.
          </p>
          <p>
            • Deleting a key will deactivate it, but won't affect existing run history.
          </p>
        </CardContent>
      </Card>

      {/* Add API Key Modal */}
      <AddAPIKeyModal
        open={showAddModal}
        onOpenChange={setShowAddModal}
        onSuccess={() => refetch()}
      />
    </div>
  )
}
