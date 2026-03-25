export interface TimelineRange {
  id: string;
  startMinutes: number;
  endMinutes: number;
}

interface DragTargetOptions {
  rawStartMinutes: number;
  durationMinutes: number;
  snapMinutes?: number;
  dayMinutes?: number;
}

export interface DragTargetResult {
  snappedStartMinutes: number;
  displayStartMinutes: number;
  isOutsideDay: boolean;
}

export function getDragTarget({
  rawStartMinutes,
  durationMinutes,
  snapMinutes = 15,
  dayMinutes = 24 * 60
}: DragTargetOptions): DragTargetResult {
  const snappedStartMinutes = Math.round(rawStartMinutes / snapMinutes) * snapMinutes;
  const maxStartMinutes = Math.max(0, dayMinutes - durationMinutes);
  const isOutsideDay = snappedStartMinutes < 0 || snappedStartMinutes + durationMinutes > dayMinutes;

  return {
    snappedStartMinutes,
    displayStartMinutes: clamp(snappedStartMinutes, 0, maxStartMinutes),
    isOutsideDay
  };
}

export function findOverlappingRangeIds(
  ranges: TimelineRange[],
  movingId: string,
  candidateStartMinutes: number,
  candidateEndMinutes: number
): string[] {
  return ranges
    .filter(range => range.id !== movingId)
    .filter(range => candidateStartMinutes < range.endMinutes && candidateEndMinutes > range.startMinutes)
    .map(range => range.id);
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}
