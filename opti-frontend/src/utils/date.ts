/**
 * Get the current local date in YYYY-MM-DD format.
 * Uses local timezone instead of UTC to avoid date drift around midnight.
 */
export function getLocalDateString(): string {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}
