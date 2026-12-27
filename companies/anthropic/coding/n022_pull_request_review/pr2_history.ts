/** Shortens a chat so that it fits the token limit of the model. */

export type Message = {
  role: "user" | "assistant";
  text: string;
  toolCallIds?: string[]; // tools that this assistant message asks for
  toolResultIds?: string[]; // answers that this user message carries
};

/** Returns the part of the chat to send, using at most `maxTokens` tokens. */
export function trimHistory(
  messages: Message[],
  countTokens: (message: Message) => number,
  maxTokens?: number,
): Message[] {
  const limit = maxTokens || 100_000;
  let total = messages.reduce((sum, message) => sum + countTokens(message), 0);
  while (total > limit) {
    const dropped = messages.pop()!;
    total -= countTokens(dropped);
  }
  return messages;
}
