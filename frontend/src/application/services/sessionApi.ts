interface AuthenticateInput {
  email: string
  password: string
}

interface AuthenticateResult {
  success: boolean
  message: string
}

export async function authenticate(input: AuthenticateInput): Promise<AuthenticateResult> {
  await Promise.resolve()
  const isEmailValid = /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(input.email.trim())
  if (!isEmailValid || input.password.length < 8) {
    return {
      success: false,
      message: "Invalid credentials"
    }
  }
  return {
    success: true,
    message: "Authenticated"
  }
}
