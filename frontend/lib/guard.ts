// SPAR never shows code or a solution in the coach panel. The backend already
// rejects coach output that contains code; this is a second check in the UI.
const CODE_PATTERNS = [
  /```/,
  /#include\s*</,
  /\b(for|while|if)\s*\([^)]*\)\s*\{/,
  /\b(int|long long|vector<|auto)\s+\w+\s*(=|\(|\[)/,
  /;\s*\n|;\s*\}/,
  /\breturn\s+[^.?!]*;/,
];

export function looksLikeCode(text: string): boolean {
  return CODE_PATTERNS.some((re) => re.test(text));
}
