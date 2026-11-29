const acceptedTypes = new Set(['application/pdf', 'image/png', 'image/jpeg'])
const acceptedExtensions = /\.(pdf|png|jpe?g)$/i

export function validateInvoiceFile(file: File): string | null {
  if (!acceptedTypes.has(file.type) && !acceptedExtensions.test(file.name)) {
    return 'Choose a PDF, PNG, or JPG file.'
  }

  return null
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function parseOptionalNumber(value: string): number | null {
  if (value.trim() === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}