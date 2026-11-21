import { useState } from 'react'
import { useAuth } from '@/contexts/AuthContext'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, AlertCircle } from 'lucide-react'

export function LoginPage() {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    try {
      await login(email, password)
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please verify your credentials.')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex">
      {/* Left side - Branding */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-primary/5 via-background to-background border-r border-border items-center justify-center p-12">
        <div className="max-w-md">
          <div className="flex items-center gap-3 mb-8">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 border border-primary/20">
              <svg 
                viewBox="0 0 24 24" 
                className="h-7 w-7 text-primary" 
                fill="none" 
                stroke="currentColor" 
                strokeWidth="2"
              >
                <path d="M12 2L2 7l10 5 10-5-10-5z" />
                <path d="M2 17l10 5 10-5M2 12l10 5 10-5" />
              </svg>
            </div>
            <div>
              <h1 className="text-2xl font-semibold">Finomaly</h1>
              <p className="text-sm text-muted-foreground">Fraud Detection System</p>
            </div>
          </div>
          <p className="text-lg text-foreground/90 leading-relaxed mb-4">
            Advanced AI-powered transaction monitoring and fraud detection for financial institutions.
          </p>
          <p className="text-sm text-muted-foreground leading-relaxed">
            Detect the unusual. Protect the valuable.
          </p>
          
          {/* Feature list */}
          <div className="mt-12 space-y-4">
            {[
              'Real-time transaction monitoring',
              'ML-powered risk assessment',
              'Automated fraud detection',
              'Comprehensive investigation tools'
            ].map((feature, i) => (
              <div key={i} className="flex items-start gap-3">
                <div className="flex h-5 w-5 items-center justify-center rounded bg-primary/10 mt-0.5">
                  <svg 
                    viewBox="0 0 20 20" 
                    fill="currentColor" 
                    className="h-3 w-3 text-primary"
                  >
                    <path 
                      fillRule="evenodd" 
                      d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" 
                      clipRule="evenodd" 
                    />
                  </svg>
                </div>
                <p className="text-sm text-muted-foreground">{feature}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right side - Login form */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-sm">
          {/* Mobile logo */}
          <div className="lg:hidden flex items-center gap-2 mb-8 justify-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 border border-primary/20">
              <svg 
                viewBox="0 0 24 24" 
                className="h-6 w-6 text-primary" 
                fill="none" 
                stroke="currentColor" 
                strokeWidth="2"
              >
                <path d="M12 2L2 7l10 5 10-5-10-5z" />
                <path d="M2 17l10 5 10-5M2 12l10 5 10-5" />
              </svg>
            </div>
            <div>
              <h1 className="text-xl font-semibold">Finomaly</h1>
            </div>
          </div>

          <div className="mb-6">
            <h2 className="text-2xl font-semibold tracking-tight">Sign in to your account</h2>
            <p className="text-sm text-muted-foreground mt-1">
              Enter your credentials to access the system
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email" className="text-sm font-medium">
                Email address
              </Label>
              <Input
                id="email"
                type="email"
                placeholder="you@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                disabled={isLoading}
                autoComplete="email"
                className="h-10"
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="password" className="text-sm font-medium">
                  Password
                </Label>
                <button 
                  type="button"
                  className="text-xs text-primary hover:underline"
                >
                  Forgot password?
                </button>
              </div>
              <Input
                id="password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                disabled={isLoading}
                autoComplete="current-password"
                className="h-10"
              />
            </div>

            {error && (
              <Alert variant="destructive" className="py-2">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription className="text-sm">{error}</AlertDescription>
              </Alert>
            )}

            <Button 
              type="submit" 
              className="w-full h-10" 
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Signing in...
                </>
              ) : (
                'Sign in'
              )}
            </Button>
          </form>

          {/* Demo credentials - more subtle */}
          <div className="mt-8 p-4 bg-muted/30 border border-border rounded-lg">
            <p className="text-xs text-muted-foreground mb-2 font-medium">Demo Access:</p>
            <div className="space-y-1.5 text-xs mono">
              <div className="flex flex-col gap-0.5">
                <span className="text-muted-foreground">Administrator</span>
                <span className="text-foreground/80">admin@finomaly.ai</span>
                <span className="text-foreground/80">Finomaly2024!Admin</span>
              </div>
              <div className="border-t border-border my-2" />
              <div className="flex flex-col gap-0.5">
                <span className="text-muted-foreground">Analyst</span>
                <span className="text-foreground/80">analyst@finomaly.ai</span>
                <span className="text-foreground/80">Analyst2024!</span>
              </div>
            </div>
          </div>

          {/* Footer */}
          <p className="text-center text-xs text-muted-foreground mt-8">
            Protected by enterprise-grade security
          </p>
        </div>
      </div>
    </div>
  )
}
