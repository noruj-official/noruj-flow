import { FormEvent, useMemo, useState } from "react"

import { connectRepository } from "../../application/services/repositoryApi"
import { authenticate } from "../../application/services/sessionApi"
import type { DatabaseProvider } from "../../domain/database"
import "./login.css"

interface LoginPageProps {
  onAuthenticated: () => void
}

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

export function LoginPage({ onAuthenticated }: LoginPageProps) {
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [provider, setProvider] = useState<DatabaseProvider>("postgres")
  const [postgres, setPostgres] = useState(defaultPostgres)
  const [sqlite, setSqlite] = useState(defaultSqlite)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isConnectingRepository, setIsConnectingRepository] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [repositoryMessage, setRepositoryMessage] = useState<string>("")
  const [repositoryConnected, setRepositoryConnected] = useState<boolean | null>(null)

  const isFormValid = useMemo(() => {
    return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim()) && password.length >= 8
  }, [email, password])

  const canConnectRepository = useMemo(() => {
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

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setIsSubmitting(true)
    setErrorMessage(null)
    const result = await authenticate({ email, password })
    setIsSubmitting(false)
    if (result.success) {
      onAuthenticated()
      return
    }
    setErrorMessage(result.message)
  }

  const onConnectRepository = async (event: FormEvent) => {
    event.preventDefault()
    setIsConnectingRepository(true)
    setRepositoryConnected(null)
    setRepositoryMessage("")
    try {
      const result = await connectRepository({
        provider,
        postgres,
        sqlite
      })
      setRepositoryConnected(result.success)
      setRepositoryMessage(result.message)
    } catch (error) {
      setRepositoryConnected(false)
      setRepositoryMessage(String(error))
    } finally {
      setIsConnectingRepository(false)
    }
  }

  return (
    <main className="login-shell">
      <section className="login-card">
        <h1>Sign In</h1>
        <p>Onboarding is complete. Sign in to continue to the administration workspace.</p>
        <form className="login-form" onSubmit={onSubmit}>
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
            />
          </label>
          <button type="submit" disabled={!isFormValid || isSubmitting}>
            {isSubmitting ? "Signing in..." : "Sign In"}
          </button>
        </form>
        {errorMessage ? <p className="status-error">{errorMessage}</p> : null}

        <form className="login-form repository-form" onSubmit={onConnectRepository}>
          <h2>Connect Repository Service</h2>
          <p>Connect a PostgreSQL or SQLite metadata repository from the login screen.</p>
          <label>
            Provider
            <select
              value={provider}
              onChange={(event) => {
                setProvider(event.target.value as DatabaseProvider)
                setRepositoryConnected(null)
                setRepositoryMessage("")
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
                    setRepositoryConnected(null)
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
                    setRepositoryConnected(null)
                  }}
                />
              </label>
              <label>
                Database
                <input
                  value={postgres.database}
                  onChange={(event) => {
                    setPostgres({ ...postgres, database: event.target.value })
                    setRepositoryConnected(null)
                  }}
                />
              </label>
              <label>
                User
                <input
                  value={postgres.user}
                  onChange={(event) => {
                    setPostgres({ ...postgres, user: event.target.value })
                    setRepositoryConnected(null)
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
                    setRepositoryConnected(null)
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
                  setRepositoryConnected(null)
                }}
              />
            </label>
          )}
          <button type="submit" disabled={!canConnectRepository || isConnectingRepository}>
            {isConnectingRepository ? "Connecting..." : "Connect Repository"}
          </button>
          {repositoryConnected !== null ? (
            <p className={repositoryConnected ? "status-success" : "status-error"}>
              {repositoryMessage}
            </p>
          ) : null}
        </form>
      </section>
    </main>
  )
}
