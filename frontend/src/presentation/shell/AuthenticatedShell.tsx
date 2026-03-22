import type { ReactNode } from "react"

import "./authenticated-shell.css"

export type AppModule = "repository" | "mappings" | "workflows" | "sessions"

interface AuthenticatedShellProps {
  activeModule: AppModule
  navigationItems?: AppModule[]
  onSelectModule: (module: AppModule) => void
  onLogout: () => void
  children: ReactNode
}

const moduleLabels: Record<AppModule, string> = {
  repository: "Main Repository",
  mappings: "Mappings",
  workflows: "Workflows",
  sessions: "Sessions"
}

const moduleDescription: Record<AppModule, string> = {
  repository: "Manage repository connectivity and workspace access.",
  mappings: "Design source, target, and transformation definitions.",
  workflows: "Configure workflows and trigger execution in the current repository context.",
  sessions: "Inspect run history, status, logs, and metrics in a dedicated session view."
}

const defaultNavigationItems: AppModule[] = ["repository", "mappings", "workflows", "sessions"]

export function AuthenticatedShell({
  activeModule,
  navigationItems = defaultNavigationItems,
  onSelectModule,
  onLogout,
  children
}: AuthenticatedShellProps) {
  return (
    <div className="app-shell">
      <aside className="app-shell-sidebar">
        <h1>Noruj-Flow</h1>
        <p>Administration Workspace</p>
        <nav className="app-shell-nav">
          {navigationItems.map((item) => (
            <button
              key={item}
              type="button"
              className={item === activeModule ? "active" : ""}
              onClick={() => onSelectModule(item)}
            >
              {moduleLabels[item]}
            </button>
          ))}
        </nav>
      </aside>
      <div className="app-shell-main">
        <header className="app-shell-header">
          <div>
            <h2>{moduleLabels[activeModule]}</h2>
            <p>{moduleDescription[activeModule]}</p>
          </div>
          <button type="button" onClick={onLogout}>
            Logout
          </button>
        </header>
        <section className="app-shell-content">{children}</section>
      </div>
    </div>
  )
}
