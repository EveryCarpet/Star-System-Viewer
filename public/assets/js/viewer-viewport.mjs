// These are display-space values in CSS pixels, not astronomical distances.
export function viewportBaseScale(widthPx, heightPx) {
  const paddingPx = 76;
  return Math.max(20, Math.min(widthPx, heightPx) / 2 - paddingPx);
}

export function resizeViewportPan(pan, previous, next) {
  const valid = size => size && Number.isFinite(size.widthPx) && size.widthPx > 0
    && Number.isFinite(size.heightPx) && size.heightPx > 0;
  if (!valid(previous) || !valid(next)) return {x:pan.x, y:pan.y};
  // Keep the world location at the viewport center fixed. Do not focus the selected body.
  const ratio = viewportBaseScale(next.widthPx, next.heightPx)
    / viewportBaseScale(previous.widthPx, previous.heightPx);
  return {x:pan.x * ratio, y:pan.y * ratio};
}

