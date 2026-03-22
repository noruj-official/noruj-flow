import { FormEvent, useMemo, useState } from "react"

import { completeOnboarding, testConnection } from "../../application/services/onboardingApi"
import type { AdminSetupInput, DatabaseProvider } from "../../domain/database"
import "./onboarding.css"

const defaultPostgres = {
  host: "localhost",
  port: 5432,
  database: "",
  user: "",
  password: ""
}

const defaultSqlite = {
  filePath: "./noruj-flow.db"
}

const defaultAdmin: AdminSetupInput = {
  email: "",
  fullName: "",
  password: ""
}

interface OnboardingPageProps {
  onCompleted: () => void
}

export function OnboardingPage({ onCompleted }: OnboardingPageProps) {
  const [provider, setProvider] = useState<DatabaseProvider>("postgres")
  const [postgres, setPostgres] = useState(defaultPostgres)
  const [sqlite, setSqlite] = useState(defaultSqlite)
  const [admin, setAdmin] = useState(defaultAdmin)
  const [isTesting, setIsTesting] = useState(false)
  const [isCompleting, setIsCompleting] = useState(false)
  const [resultMessage, setResultMessage] = useState<string>("")
  const [resultSuccess, setResultSuccess] = useState<boolean | null>(null)
  const [isDatabaseValidated, setIsDatabaseValidated] = useState(false)
  const [configPath, setConfigPath] = useState<string | null>(null)

  const canSubmit = useMemo(() => {
    if (provider === "postgres") {
      return (
        postgres.host.trim().length > 0 &&
        postgres.database.trim().length > 0 &&
        postgres.user.trim().length > 0 &&
        postgres.password.trim().length > 0
      )
    }
    return sqlite.filePath.trim().length > 0
  }, [provider, postgres, sqlite])

  const canSubmitAdmin = useMemo(() => {
    return (
      admin.email.trim().length > 0 &&
      /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(admin.email.trim()) &&
      admin.fullName.trim().length > 0 &&
      admin.password.length >= 8
    )
  }, [admin])

  const onSubmitConnection = async (event: FormEvent) => {
    event.preventDefault()
    setIsTesting(true)
    setIsDatabaseValidated(false)
    setConfigPath(null)
    setResultSuccess(null)
    setResultMessage("")
    const response = await testConnection({
      provider,
      postgres,
      sqlite
    })
    setResultSuccess(response.success)
    setResultMessage(response.message)
    setIsDatabaseValidated(response.success)
    setIsTesting(false)
  }

  const onSubmitAdmin = async (event: FormEvent) => {
    event.preventDefault()
    setIsCompleting(true)
    setResultSuccess(null)
    setResultMessage("")
    setConfigPath(null)
    const response = await completeOnboarding({
      provider,
      postgres,
      sqlite,
      admin
    })
    setResultSuccess(response.success)
    setResultMessage(response.message)
    setConfigPath(response.configPath)
    setIsCompleting(false)
    if (response.success) {
      onCompleted()
    }
  }

  return (
    <main className="onboarding-shell">
      <section className="onboarding-card">
        <h1>Database Setup</h1>
        <p>Choose your provider and test connectivity before continuing onboarding.</p>

        <form onSubmit={onSubmitConnection} className="onboarding-form">
          <label>
            Provider
            <select
              value={provider}
              onChange={(event) => {
                setProvider(event.target.value as DatabaseProvider)
                setIsDatabaseValidated(false)
                setConfigPath(null)
              }}
            >
              <option value="postgres">PostgreSQL</option>
              <option value="sqlite">SQLite</option>
            </select>
          </label>

          {provider === "postgres" ? (
            <>
              <label>
                Host
                <input
                  value={postgres.host}
                  onChange={(event) => {
                    setPostgres({ ...postgres, host: event.target.value })
                    setIsDatabaseValidated(false)
                  }}
                />
              </label>
              <label>
                Port
                <input
                  type="number"
                  value={postgres.port}
                  onChange={(event) => {
                    setPostgres({ ...postgres, port: Number(event.target.value) })
                    setIsDatabaseValidated(false)
                  }}
                />
              </label>
              <label>
                Database
                <input
                  value={postgres.database}
                  onChange={(event) => {
                    setPostgres({ ...postgres, database: event.target.value })
                    setIsDatabaseValidated(false)
                  }}
                />
              </label>
              <label>
                User
                <input
                  value={postgres.user}
                  onChange={(event) => {
                    setPostgres({ ...postgres, user: event.target.value })
                    setIsDatabaseValidated(false)
                  }}
                />
              </label>
              <label>
                Password
                <input
                  type="password"
                  value={postgres.password}
                  onChange={(event) => {
                    setPostgres({ ...postgres, password: event.target.value })
                    setIsDatabaseValidated(false)
                  }}
                />
              </label>
            </>
          ) : (
            <label>
              SQLite File Path
              <input
                value={sqlite.filePath}
                onChange={(event) => {
                  setSqlite({ ...sqlite, filePath: event.target.value })
                  setIsDatabaseValidated(false)
                }}
              />
            </label>
          )}

          <button type="submit" disabled={!canSubmit || isTesting}>
            {isTesting ? "Testing..." : "Test Connection"}
          </button>
        </form>

        {isDatabaseValidated ? (
          <form onSubmit={onSubmitAdmin} className="onboarding-form admin-form">
            <h2>Admin Setup</h2>
            <p>Create the first admin account to finish onboarding and generate config.xml.</p>
            <label>
              Email
              <input
                type="email"
                value={admin.email}
                onChange={(event) => setAdmin({ ...admin, email: event.target.value })}
              />
            </label>
            <label>
              Full Name
              <input
                value={admin.fullName}
                onChange={(event) => setAdmin({ ...admin, fullName: event.target.value })}
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={admin.password}
                onChange={(event) => setAdmin({ ...admin, password: event.target.value })}
              />
            </label>
            <button type="submit" disabled={!canSubmitAdmin || isCompleting}>
              {isCompleting ? "Completing..." : "Complete Onboarding"}
            </button>
          </form>
        ) : null}

        {resultSuccess !== null ? (
          <p className={resultSuccess ? "status-success" : "status-error"}>{resultMessage}</p>
        ) : null}

        {resultSuccess && configPath ? (
          <p className="status-success">config.xml generated at: {configPath}</p>
        ) : null}
      </section>
    </main>
  )
}
