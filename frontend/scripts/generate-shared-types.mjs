import { spawnSync } from "node:child_process"
import { mkdtempSync, readFileSync, rmSync } from "node:fs"
import { tmpdir } from "node:os"
import path from "node:path"
import process from "node:process"
import { fileURLToPath } from "node:url"

const scriptDirectory = path.dirname(fileURLToPath(import.meta.url))
const frontendRoot = path.resolve(scriptDirectory, "..")
const backendRoot = path.resolve(frontendRoot, "..", "backend")
const backendExportScript = path.resolve(backendRoot, "scripts", "export_openapi.py")
const generatedTypesPath = path.resolve(frontendRoot, "src", "shared", "api-types.generated.ts")
const checkMode = process.argv.includes("--check")

function runCommand(command, args, cwd) {
  const result = spawnSync(command, args, { cwd, stdio: "inherit" })
  if (result.error) {
    return false
  }
  return result.status === 0
}

function exportOpenApi(openApiPath) {
  const pythonCommands =
    process.platform === "win32"
      ? [
          ["python", [backendExportScript, openApiPath]],
          ["py", ["-3", backendExportScript, openApiPath]]
        ]
      : [
          ["python3", [backendExportScript, openApiPath]],
          ["python", [backendExportScript, openApiPath]]
        ]
  for (const [command, args] of pythonCommands) {
    if (runCommand(command, args, backendRoot)) {
      return
    }
  }
  throw new Error("Failed to export OpenAPI schema from backend contracts.")
}

function generateTypes(openApiPath, outputPath) {
  const openApiCliPath = path.resolve(
    frontendRoot,
    "node_modules",
    "openapi-typescript",
    "bin",
    "cli.js"
  )
  if (!runCommand(process.execPath, [openApiCliPath, openApiPath, "-o", outputPath], frontendRoot)) {
    throw new Error("Failed to generate TypeScript definitions from OpenAPI schema.")
  }
}

function readFile(pathToRead) {
  return readFileSync(pathToRead, { encoding: "utf-8" }).replace(/\r\n/g, "\n")
}

function main() {
  const tempDirectory = mkdtempSync(path.join(tmpdir(), "noruj-flow-types-"))
  const openApiPath = path.join(tempDirectory, "openapi.json")
  const outputPath = checkMode
    ? path.join(tempDirectory, "api-types.generated.ts")
    : generatedTypesPath
  try {
    exportOpenApi(openApiPath)
    generateTypes(openApiPath, outputPath)
    if (checkMode) {
      const generatedContent = readFile(outputPath)
      const existingContent = readFile(generatedTypesPath)
      if (generatedContent !== existingContent) {
        throw new Error("Generated shared types are stale. Run npm run generate:types.")
      }
    }
  } finally {
    rmSync(tempDirectory, { recursive: true, force: true })
  }
}

main()
