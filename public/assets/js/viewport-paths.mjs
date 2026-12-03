// Display-only clipping in CSS pixels. Never change the scientific/world coordinates.
export function clipPolylineToViewport(points, widthPx, heightPx, paddingPx = 4) {
  if (![widthPx, heightPx, paddingPx].every(Number.isFinite)
      || widthPx <= 0 || heightPx <= 0 || paddingPx < 0) return [];
  const bounds = {left:-paddingPx, top:-paddingPx, right:widthPx+paddingPx, bottom:heightPx+paddingPx};
  const runs = [];
  let run = null, distancePx = 0;
  for (let index = 1; index < points.length; index++) {
    const start = points[index-1], end = points[index];
    if (![start?.x,start?.y,end?.x,end?.y].every(Number.isFinite)) {
      run = null; distancePx = 0; continue;
    }
    const lengthPx = Math.hypot(end.x-start.x, end.y-start.y);
    if (!Number.isFinite(lengthPx)) {run = null; distancePx = 0; continue;}
    if (lengthPx === 0) continue;
    const clipped = clipSegment(start, end, bounds);
    if (clipped && clipped.enter < clipped.exit) {
      if (!run || clipped.enter > 0) {
        run = {points:[clipped.start], startDistancePx:distancePx + lengthPx*clipped.enter};
        runs.push(run);
      }
      run.points.push(clipped.end);
      if (clipped.exit < 1) run = null;
    } else {
      run = null;
    }
    distancePx += lengthPx;
  }
  return runs;
}

function clipSegment(start, end, bounds) {
  let enter = 0, exit = 1;
  const dx = end.x-start.x, dy = end.y-start.y;
  // Intersect the segment's parameter interval with the two viewport slabs.
  for (const [origin, delta, minimum, maximum] of [
    [start.x,dx,bounds.left,bounds.right], [start.y,dy,bounds.top,bounds.bottom],
  ]) {
    if (delta === 0) {
      if (origin < minimum || origin > maximum) return null;
      continue;
    }
    const first = (minimum-origin)/delta, last = (maximum-origin)/delta;
    enter = Math.max(enter, Math.min(first,last));
    exit = Math.min(exit, Math.max(first,last));
    if (enter > exit) return null;
  }
  const pointAt = parameter => ({
    x:Math.min(bounds.right, Math.max(bounds.left, start.x+dx*parameter)),
    y:Math.min(bounds.bottom, Math.max(bounds.top, start.y+dy*parameter)),
  });
  return {start:pointAt(enter), end:pointAt(exit), enter, exit};
}

export function strokeDashedPolylineInViewport(context, points, widthPx, heightPx, dash, paddingPx = 4) {
  const runs = clipPolylineToViewport(points, widthPx, heightPx, paddingPx);
  if (!runs.length) return;
  // Odd-length Canvas dash lists repeat twice. Keep phase across offscreen sections.
  const periodPx = dash.reduce((sum, value) => sum+value, 0) * (dash.length % 2 ? 2 : 1);
  context.save();
  context.setLineDash(dash);
  const originalOffsetPx = context.lineDashOffset;
  for (const run of runs) {
    context.lineDashOffset = periodPx > 0 ? (originalOffsetPx+run.startDistancePx) % periodPx : originalOffsetPx;
    context.beginPath();
    context.moveTo(run.points[0].x, run.points[0].y);
    for (const point of run.points.slice(1)) context.lineTo(point.x, point.y);
    context.stroke();
  }
  context.restore();
}

