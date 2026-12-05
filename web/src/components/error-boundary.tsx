import { RotateCw } from 'lucide-react'
import { Component, type ErrorInfo, type ReactNode } from 'react'

import { Button } from '@/components/ui/button'

interface Props {
  children: ReactNode
  /** Changing this (e.g. the route) clears a caught error. */
  resetKey?: string
}

interface State {
  error: Error | null
}

/** Catches a render crash in a screen and offers a reload instead of a blank page. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidUpdate(prevProps: Props) {
    if (this.state.error && prevProps.resetKey !== this.props.resetKey) this.setState({ error: null })
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Screen crashed', error, info.componentStack)
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div role="alert" className="mx-auto flex w-full max-w-md flex-col items-center gap-4 py-12 text-center">
        <h1 className="text-2xl font-semibold tracking-tight">Something went wrong</h1>
        <p className="text-muted-foreground">This screen hit an error. Reload the app to try again.</p>
        <Button
          className="h-11 gap-2"
          onClick={() => {
            window.location.reload()
          }}
        >
          <RotateCw /> Reload
        </Button>
      </div>
    )
  }
}
