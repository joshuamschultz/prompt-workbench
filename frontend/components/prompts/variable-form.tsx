"use client"

import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { extractVariables, formatVariableName, validateVariables } from '@/lib/utils/variable-extraction'
import { AlertCircle } from 'lucide-react'

interface VariableFormProps {
  /** The prompt content containing {{variable}} placeholders */
  content: string
  /** Initial variable values (e.g., from previous run) */
  initialValues?: Record<string, string>
  /** Callback when form is submitted with valid values */
  onSubmit: (variables: Record<string, string>) => void
  /** Callback when form is cancelled */
  onCancel?: () => void
  /** Whether the form is in a loading/submitting state */
  isLoading?: boolean
  /** Custom submit button text */
  submitText?: string
}

/**
 * Variable Form Component
 *
 * Auto-generates form fields for variables found in prompt content.
 * Variables use the {{variable_name}} syntax.
 *
 * Features:
 * - Automatic variable extraction from content
 * - Pre-populated fields from initialValues
 * - Real-time validation (all fields required)
 * - Formatted labels (snake_case → Title Case)
 * - Clear error states
 * - Loading states during submission
 *
 * @example
 * ```tsx
 * <VariableForm
 *   content="Hello {{name}}, you are {{age}} years old"
 *   initialValues={{ name: "Alice" }}
 *   onSubmit={(vars) => console.log(vars)}
 *   onCancel={() => console.log("Cancelled")}
 * />
 * ```
 */
export function VariableForm({
  content,
  initialValues = {},
  onSubmit,
  onCancel,
  isLoading = false,
  submitText = 'Run Prompt'
}: VariableFormProps) {
  // Extract variables from content
  const variables = extractVariables(content)

  // Form state
  const [values, setValues] = useState<Record<string, string>>(() => {
    // Initialize with initial values or empty strings
    const initial: Record<string, string> = {}
    variables.forEach(varName => {
      initial[varName] = initialValues[varName] || ''
    })
    return initial
  })

  const [errors, setErrors] = useState<string[]>([])
  const [touched, setTouched] = useState<Record<string, boolean>>({})

  // Update values when initialValues or content changes
  useEffect(() => {
    const newValues: Record<string, string> = {}
    variables.forEach(varName => {
      newValues[varName] = initialValues[varName] || values[varName] || ''
    })
    setValues(newValues)
  }, [content]) // Only re-run when content changes

  // Handle input change
  const handleChange = (varName: string, value: string) => {
    setValues(prev => ({
      ...prev,
      [varName]: value
    }))
    // Mark field as touched
    setTouched(prev => ({
      ...prev,
      [varName]: true
    }))
  }

  // Handle form submission
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    // Validate all fields
    const validation = validateVariables(content, values)

    if (!validation.isValid) {
      setErrors(validation.missing)
      // Mark all missing fields as touched
      const newTouched = { ...touched }
      validation.missing.forEach(varName => {
        newTouched[varName] = true
      })
      setTouched(newTouched)
      return
    }

    // Clear errors and submit
    setErrors([])
    onSubmit(values)
  }

  // If no variables, show message
  if (variables.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>No Variables Found</CardTitle>
          <CardDescription>
            This prompt doesn't contain any variables. Variables use the syntax: <code className="text-xs">{'{{variable_name}}'}</code>
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2">
            {onCancel && (
              <Button type="button" variant="outline" onClick={onCancel}>
                Cancel
              </Button>
            )}
            <Button onClick={() => onSubmit({})}>
              {submitText}
            </Button>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Fill in Variables</CardTitle>
        <CardDescription>
          Provide values for the variables in your prompt. All fields are required.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Variable inputs */}
          <div className="space-y-3">
            {variables.map(varName => {
              const hasError = touched[varName] && errors.includes(varName)
              const value = values[varName] || ''

              return (
                <div key={varName} className="space-y-1.5">
                  <Label htmlFor={`var-${varName}`}>
                    {formatVariableName(varName)}
                    <span className="text-destructive ml-1">*</span>
                  </Label>
                  <Input
                    id={`var-${varName}`}
                    value={value}
                    onChange={(e) => handleChange(varName, e.target.value)}
                    onBlur={() => setTouched(prev => ({ ...prev, [varName]: true }))}
                    placeholder={`Enter ${formatVariableName(varName).toLowerCase()}`}
                    disabled={isLoading}
                    className={hasError ? 'border-destructive' : ''}
                  />
                  {hasError && (
                    <p className="text-xs text-destructive flex items-center gap-1">
                      <AlertCircle className="h-3 w-3" />
                      This field is required
                    </p>
                  )}
                </div>
              )
            })}
          </div>

          {/* Global error message */}
          {errors.length > 0 && (
            <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              <div className="flex items-start gap-2">
                <AlertCircle className="h-4 w-4 mt-0.5" />
                <div>
                  <p className="font-medium">Please fill in all required fields</p>
                  <p className="text-xs mt-1">
                    Missing: {errors.map(formatVariableName).join(', ')}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Action buttons */}
          <div className="flex gap-2 pt-2">
            {onCancel && (
              <Button
                type="button"
                variant="outline"
                onClick={onCancel}
                disabled={isLoading}
              >
                Cancel
              </Button>
            )}
            <Button type="submit" disabled={isLoading} className="flex-1">
              {isLoading ? 'Running...' : submitText}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
