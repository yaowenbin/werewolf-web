/** C-5/B-5：预言家等私密 THOUGHT 是否对当前真人可见（便于单测）。 */
export function shouldRevealThoughtToHuman(
  audience: string[] | undefined,
  humanPlayerName: string,
): boolean {
  if (!audience?.length) return true
  const h = humanPlayerName.trim()
  return Boolean(h && audience.includes(h))
}
