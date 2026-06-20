'use client'

import { useState, type FormEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

type IntakeResponse = {
  run_id: string
  status: 'queued'
  status_url: string
}

type RunStatusResponse = {
  run_id: string
  story_id: string
  project_id: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  created_at: string
}

export default function IntakeTriggerCard() {
  const [storyId, setStoryId] = useState('story_shipfree_demo')
  const [projectId, setProjectId] = useState('project_shipfree_demo')
  const [manifestVersion, setManifestVersion] = useState('0.1.0')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [intakeResponse, setIntakeResponse] = useState<IntakeResponse | null>(null)
  const [runStatus, setRunStatus] = useState<RunStatusResponse | null>(null)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setIsSubmitting(true)
    setErrorMessage('')
    setIntakeResponse(null)
    setRunStatus(null)

    try {
      const response = await fetch('/api/intake/story', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
        },
        body: JSON.stringify({
          story_id: storyId.trim(),
          project_id: projectId.trim(),
          manifest_version: manifestVersion.trim(),
        }),
      })

      const payload = (await response.json()) as IntakeResponse | { error?: string; detail?: string }

      if (!response.ok) {
        const message = 'error' in payload ? payload.error : payload.detail
        throw new Error(message || 'Unable to trigger intake')
      }

      const intake = payload as IntakeResponse
      setIntakeResponse(intake)

      const statusResponse = await fetch(intake.status_url)
      if (!statusResponse.ok) {
        throw new Error('Intake triggered, but the run status could not be retrieved.')
      }

      const statusPayload = (await statusResponse.json()) as RunStatusResponse
      setRunStatus(statusPayload)
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Failed to trigger intake')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className='rounded-lg border p-6 shadow-sm'>
      <div className='mb-4'>
        <h2 className='text-lg font-semibold'>Story intake</h2>
        <p className='text-sm text-muted-foreground'>
          Trigger the ShipFree intake flow and inspect the returned run id.
        </p>
      </div>

      <form className='space-y-4' onSubmit={handleSubmit}>
        <div className='grid gap-3 sm:grid-cols-3'>
          <div className='space-y-2'>
            <Label htmlFor='story-id'>Story ID</Label>
            <Input
              id='story-id'
              value={storyId}
              onChange={(event) => setStoryId(event.target.value)}
              placeholder='story_shipfree_demo'
            />
          </div>

          <div className='space-y-2'>
            <Label htmlFor='project-id'>Project ID</Label>
            <Input
              id='project-id'
              value={projectId}
              onChange={(event) => setProjectId(event.target.value)}
              placeholder='project_shipfree_demo'
            />
          </div>

          <div className='space-y-2'>
            <Label htmlFor='manifest-version'>Manifest version</Label>
            <Input
              id='manifest-version'
              value={manifestVersion}
              onChange={(event) => setManifestVersion(event.target.value)}
              placeholder='0.1.0'
            />
          </div>
        </div>

        <div className='flex items-center gap-3'>
          <Button type='submit' disabled={isSubmitting}>
            {isSubmitting ? 'Triggering...' : 'Trigger intake'}
          </Button>
          <span className='text-sm text-muted-foreground'>
            Uses the repo-local proxy to reach services/api.
          </span>
        </div>
      </form>

      {errorMessage ? (
        <p className='mt-4 rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive'>
          {errorMessage}
        </p>
      ) : null}

      {intakeResponse ? (
        <div className='mt-4 space-y-3 rounded-md border bg-muted/30 p-4 text-sm'>
          <div className='flex flex-wrap items-center gap-2'>
            <span className='font-medium'>Run ID:</span>
            <code className='rounded bg-background px-2 py-1 text-xs'>{intakeResponse.run_id}</code>
            <span className='rounded-full bg-primary/10 px-2 py-1 text-xs font-medium text-primary'>
              {intakeResponse.status}
            </span>
          </div>

          <div>
            <span className='font-medium'>Status URL:</span>{' '}
            <a className='text-primary underline underline-offset-4' href={intakeResponse.status_url}>
              {intakeResponse.status_url}
            </a>
          </div>

          {runStatus ? (
            <pre className='overflow-x-auto rounded bg-background p-3 text-xs leading-5'>
              {JSON.stringify(runStatus, null, 2)}
            </pre>
          ) : null}
        </div>
      ) : null}
    </section>
  )
}