import { spawn } from "node:child_process"
import path from "node:path"
import process from "node:process"

const frontendRoot = path.resolve(process.cwd(), "frontend")
const viteCliPath = path.resolve(frontendRoot, "node_modules", "vite", "bin", "vite.js")

const child = spawn(process.execPath, [viteCliPath], {
  cwd: frontendRoot,
  stdio: "inherit"
})

child.on("exit", (code) => {
  process.exit(code ?? 1)
})

child.on("error", () => {
  process.exit(1)
})
