import { Outlet, Link, useLocation } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/services/api'
import { useAuth } from '@/contexts/AuthContext'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  LayoutDashboard,
  CreditCard,
  AlertTriangle,
  Search,
  LogOut,
  User,
  ChevronDown,
} from 'lucide-react'
import { cn } from '@/lib/utils'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Transactions', href: '/transactions', icon: CreditCard },
  { name: 'Alerts', href: '/alerts', icon: AlertTriangle },
  { name: 'Investigations', href: '/investigations', icon: Search },
]

export function MainLayout() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const health = useQuery({
    queryKey: ['api-health'],
    queryFn: async ({ signal }) => {
      const { data } = await api.get<{ status: string; version: string }>('/health', {
        signal,
        timeout: 4000,
      })
      if (data.status !== 'healthy' || typeof data.version !== 'string') {
        throw new Error('Unexpected API health response')
      }
      return data
    },
    refetchInterval: 30_000,
    retry: false,
  })
  const status = health.isError ? 'API check failed' : health.isPending ? 'Checking API' : 'API reachable'


  return (
    <div className="flex min-h-screen flex-col bg-background">
      {/* Top Navigation Bar - Realistic fintech design */}
      <header className="sticky top-0 z-50 w-full border-b border-border bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/80">
        <div className="flex h-14 items-center px-4 lg:px-6">
          {/* Logo */}
          <Link 
            to="/dashboard" 
            className="flex items-center gap-2 font-semibold hover:opacity-80 transition-opacity"
          >
            <div className="flex h-7 w-7 items-center justify-center rounded bg-primary/10">
              <svg 
                viewBox="0 0 24 24" 
                className="h-4 w-4 text-primary" 
                fill="none" 
                stroke="currentColor" 
                strokeWidth="2"
              >
                <path d="M12 2L2 7l10 5 10-5-10-5z" />
                <path d="M2 17l10 5 10-5M2 12l10 5 10-5" />
              </svg>
            </div>
            <span className="text-sm">Finomaly</span>
          </Link>

          {/* Navigation Links - Desktop */}
          <nav className="mx-6 hidden md:flex items-center gap-1 text-sm">
            {navigation.map((item) => {
              const Icon = item.icon
              const isActive = location.pathname.startsWith(item.href)
              
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={cn(
                    'flex items-center gap-2 px-3 py-1.5 rounded-md font-medium transition-colors',
                    isActive
                      ? 'bg-accent text-foreground'
                      : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.name}</span>
                </Link>
              )
            })}
          </nav>

          {/* Right side actions */}
          <div className="ml-auto flex items-center gap-2">
            {/* User Menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button 
                  variant="ghost" 
                  size="sm" 
                  className="gap-2 px-2 h-8 data-[state=open]:bg-accent"
                >
                  <div className="h-6 w-6 rounded-full bg-primary/10 flex items-center justify-center">
                    <User className="h-3.5 w-3.5 text-primary" />
                  </div>
                  <span className="hidden sm:inline text-xs font-medium">
                    {user?.first_name}
                  </span>
                  <ChevronDown className="h-3 w-3 text-muted-foreground" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <DropdownMenuLabel>
                  <div className="flex flex-col gap-0.5">
                    <p className="text-sm font-medium">
                      {user?.first_name} {user?.last_name}
                    </p>
                    <p className="text-xs text-muted-foreground">{user?.email}</p>
                    <p className="text-xs text-muted-foreground capitalize mt-1">
                      {user?.roles.map(role => role.name).join(', ') || 'Signed in'}
                    </p>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={logout} className="text-red-400">
                  <LogOut className="mr-2 h-4 w-4" />
                  <span>Log out</span>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
        <nav aria-label="Workspace" className="flex gap-3 overflow-x-auto border-t px-4 py-2 text-sm md:hidden">
          {navigation.map(({ name, href }) => (
            <Link
              key={href}
              to={href}
              aria-current={location.pathname.startsWith(href) ? 'page' : undefined}
              className={cn('shrink-0 rounded px-2 py-1', location.pathname.startsWith(href) && 'bg-accent')}
            >
              {name}
            </Link>
          ))}
        </nav>
      </header>

      {/* Main content area */}
      <main className="container mx-auto max-w-[1600px] flex-1 p-4 lg:p-6">
        <Outlet />
      </main>

      <footer className="border-t border-border bg-card px-4 py-2 text-xs text-muted-foreground">
        <div className="container mx-auto flex max-w-[1600px] flex-wrap items-center gap-x-4 gap-y-1" role="status">
          <span>{status}</span>
          {!health.isError && health.data && <span>API v{health.data.version}</span>}
          {health.dataUpdatedAt > 0 && (
            <span>Last successful API check: {new Date(health.dataUpdatedAt).toLocaleTimeString()}</span>
          )}
        </div>
      </footer>
    </div>
  )
}
