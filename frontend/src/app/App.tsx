import { useEffect, useState } from "react"

import { fetchOnboardingStatus } from "../application/services/onboardingApi"
import { AdminPage } from "../presentation/admin/AdminPage"
import { LoginPage } from "../presentation/login/LoginPage"
import { OnboardingPage } from "../presentation/onboarding/OnboardingPage"
import { AuthenticatedShell, type AppModule } from "../presentation/shell/AuthenticatedShell"

type Route = "loading" | "onboarding" | "login" | "admin" | "workspace"
const SESSION_KEY = "noruj-flow-session"

export function App() {
  const [route, setRoute] = useState<Route>("loading")
  const [activeModule, setActiveModule] = useState<AppModule>("repository")

  useEffect(() => {
    let isMounted = true
    fetchOnboardingStatus()
      .then((onboardingCompleted) => {
        if (!isMounted) {
          return
        }
        if (!onboardingCompleted) {
          setRoute("onboarding")
          return
        }
        const hasSession = window.sessionStorage.getItem(SESSION_KEY) === "authenticated"
        if (hasSession) {
          const isWorkspace = new URLSearchParams(window.location.search).has("workspace")
          setRoute(isWorkspace ? "workspace" : "admin")
          if (isWorkspace) {
            setActiveModule("mappings")
          }
        } else {
          setRoute("login")
        }
      })
      .catch(() => {
        if (!isMounted) {
          return
        }
        setRoute("onboarding")
      })
    return () => {
      isMounted = false
    }
  }, [])

  if (route === "loading") {
    return <main style={{ padding: 24 }}>Loading...</main>
  }

  if (route === "onboarding") {
    return <OnboardingPage onCompleted={() => setRoute("login")} />
  }

  if (route === "login") {
    return (
      <LoginPage
        onAuthenticated={() => {
          window.sessionStorage.setItem(SESSION_KEY, "authenticated")
          setActiveModule("repository")
          setRoute("admin")
        }}
      />
    )
  }

  if (route === "admin" || route === "workspace") {
    const isWorkspace = route === "workspace"
    const navItems: AppModule[] = isWorkspace ? ["mappings", "workflows", "sessions"] : ["repository"]

    return (
      <AuthenticatedShell
        activeModule={activeModule}
        navigationItems={navItems}
        onSelectModule={setActiveModule}
        onLogout={() => {
          window.sessionStorage.removeItem(SESSION_KEY)
          setActiveModule("repository")
          setRoute("login")
        }}
      >
        <AdminPage activeModule={activeModule} isWorkspaceMode={isWorkspace} />
      </AuthenticatedShell>
    )
  }

  return null
}
