/** Runs the tools that the model asked for in one turn. */

export type ToolCall = { id: string; name: string; input: unknown };
export type ToolResult = { toolUseId: string; content: string; isError: boolean };
export type Tool = {
  run: (input: unknown) => Promise<string>;
  needsApproval: boolean; // true for tools that change something, such as bash
};

export async function runToolCalls(
  calls: ToolCall[],
  tools: Record<string, Tool>,
  askUser: (call: ToolCall) => Promise<boolean>,
): Promise<ToolResult[]> {
  const results: ToolResult[] = [];
  calls.forEach(async (call) => {
    const tool = tools[call.name];
    if (tool.needsApproval) {
      askUser(call);
    }
    const content = await tool.run(call.input);
    results.push({ toolUseId: call.id, content, isError: false });
  });
  return results;
}
