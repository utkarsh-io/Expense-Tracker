export function ErrorMessage({ error }: { error: string | null }) {
  return error ? <p className="form-error">{error}</p> : null
}
