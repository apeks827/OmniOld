/**
 * Shared API error type following the canonical error JSON shape
 */
export type ApiError = {
  code: string;
  message: string;
  details?: Record<string, unknown>;
};