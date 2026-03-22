import { spawn } from "node:child_process"
import process from "node:process"

const uvicornArgs = [
  "-m",
  "uvicorn",
  "app.main:app",
  "--reload",
  "--host",
  "127.0.0.1",
  "--port",
  "8000",
  "--app-dir",
  "backend"
]

const pythonCommands =
  process.platform === "win32"
    ? ["py", "python", "python3"]
    : ["python3", "python"]

function run(command) {
  return new Promise((resolve, reject) => {
    const args = command === "py" ? ["-3", ...uvicornArgs] : uvicornArgs
    const child = spawn(command, args, { stdio: "inherit" })
    child.on("error", reject)
    child.on("exit", (code) => resolve(code ?? 1))
  })
}

async function main() {
  for (let index = 0; index < pythonCommands.length; index += 1) {
    const command = pythonCommands[index]
    try {
      const exitCode = await run(command)
      process.exit(exitCode)
    } catch (error) {
      if (index === pythonCommands.length - 1) {
        throw error
      }
    }
  }
}

main().catch(() => {
  process.exit(1)
})
