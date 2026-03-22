import { spawn } from "node:child_process"
import process from "node:process"

function start(command, args) {
  const child = spawn(command, args, { stdio: "inherit" })
  return child
}

function launchBackend() {
  return start(process.execPath, ["./scripts/dev-backend.mjs"])
}

function launchFrontend() {
  return start(process.execPath, ["./scripts/dev-frontend.mjs"])
}

const backend = launchBackend()
const frontend = launchFrontend()
const children = [backend, frontend]
let shuttingDown = false

function shutdown(exitCode) {
  if (shuttingDown) {
    return
  }
  shuttingDown = true
  process.exitCode = exitCode
  children.forEach((child) => {
    if (!child.killed) {
      child.kill("SIGTERM")
    }
  })
  setTimeout(() => {
    children.forEach((child) => {
      if (!child.killed) {
        child.kill("SIGKILL")
      }
    })
  }, 1000)
}

backend.on("exit", (code) => shutdown(code ?? 1))
frontend.on("exit", (code) => shutdown(code ?? 1))

process.on("SIGINT", () => shutdown(0))
process.on("SIGTERM", () => shutdown(0))
