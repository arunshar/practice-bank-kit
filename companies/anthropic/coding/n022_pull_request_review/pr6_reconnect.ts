export type ChatMessage = { id: string; sentAt: number; text: string };

/** Joins the messages on screen with the ones fetched after a reconnect. */
export function mergeMessages(shown: ChatMessage[], fetched: ChatMessage[]): ChatMessage[] {
  const unique = [...new Set([...shown, ...fetched])];
  return unique.sort((a, b) => a.id.localeCompare(b.id));
}
