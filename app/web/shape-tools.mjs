// Dedicated tools preserve the captured grid endpoints. Freehand recognition is separate.
export function arrowPath(tail, head, headStyle = "single", control = null) {
  const markers = [
    "MARKERS",
    headStyle === "double" ? 1 : 0,
    headStyle === "none" ? 0 : 1,
    14,
  ];
  const shaft = control
    ? [
        ["P_MOVE", tail],
        ["P_QUAD", [control, head]],
        ["P_END", 2],
      ]
    : [
        ["MOVE", tail],
        ["LINE", head],
      ];
  return [markers, ...shaft, ["MARKERS", 0, 0, 0]];
}
export function circlePath(center, rim) {
  return [
    "CIRCLE",
    center,
    Math.max(1, Math.round(Math.hypot(rim[0] - center[0], rim[1] - center[1]))),
  ];
}
