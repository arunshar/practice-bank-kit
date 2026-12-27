# b122: Spoken drill on RAG, agents, MCP, Kafka and storage

**Kind:** ml-fundamentals | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** technical phone screen (60 min) | **Reported month:** Jun 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (Jun 2026).

## Problem

This is a 60 minute technical phone screen with a network and agent flavor. The first half is a spoken quiz on fundamentals. The second half can include a coding task on linked lists.

The interviewer mixes questions about your own agent project with backend basics. You explain each answer aloud and defend your choices.

The oral questions are these:

1. **RAG:** What is the architecture of a retrieval-augmented generation system, and how did you use one in a project?
2. **Agent framework:** How have you used LangGraph or LangChain, and how is your agent framework designed?
3. **Tools and MCP:** How does your agent use tools, what is MCP, and how do the tools reach the agent?
4. **Memory:** Does your system store memory? How does it get memory back? What happens when the history grows past even a very large context window?
5. **Kafka rebalancing:** What happens when Kafka rebalances a consumer group?
6. **Kafka basics:** How do topics, partitions and consumer groups relate? Do two different consumer groups receive the same messages?
7. **Networking:** What are the network layers?
8. **Concurrency:** How does concurrency differ from parallelism?
9. **Python:** What is the global interpreter lock (GIL)?
10. **Storage:** Can MySQL and Redis replace each other? Can Redis keep data permanently? How do you configure its persistence?

## Examples

The source shows no example. The prompts below were written for this bank as practice, and they are not reported questions.

| Area | Practice prompt |
|---|---|
| RAG | A user says that the assistant gave a wrong answer from the company handbook. How do you find the stage that failed? |
| Agent design | When would you use a fixed workflow, and when would you use an agent? |
| Tool use | A payment tool times out. Can the agent call it again? |
| MCP | What does MCP add when the model already supports function calling? |
| Memory | A chat reaches 200 turns. What do you send to the model on the next turn? |
| Kafka rebalancing | A topic has 6 partitions and 2 consumers. A third consumer joins. What moves? |
| Kafka groups | A topic has 6 partitions and the group has 8 consumers. What happens? |
| Networking | Which layers does one HTTPS request pass through? |
| Concurrency | Two workers update the same conversation at the same time. How do you keep it correct? |
| GIL | Four threads run a pure Python loop on a 4 core machine. How much faster is it? |
| Persistence | Redis restarts after a crash. Which writes can be missing? |

## Constraints

- The format is a 60 minute phone screen, and about the first half is spoken.
- The questions on projects expect your real system design. A list of buzzwords is not enough.
- The source states no scale, latency target or required tool version.

## Variants

- **Framework:** The agent question can be asked about LangGraph or about LangChain.
- **Second half:** The screen can end with linked-list coding. The report does not name the problem.
- **Summary form:** A shorter form of the report lists topics only, namely RAG, agent design, tool use, MCP, consumer groups, Redis and MySQL persistence, concurrency and long-context memory.

## Follow-ups

The source shows no separate follow-up questions. It does show where the candidate should be ready to go deeper:

1. **Project link:** Tie retrieval, memory and tool execution to a system that you designed.
2. **Full drawing:** Draw ingestion, embedding, retrieval, reranking, prompt assembly, tool calls and memory write-back from memory.
3. **Long history:** State a concrete policy for old turns, retrieved memories, low-value context and durable memory.
4. **Kafka example:** Explain consumer groups and a rebalance with a few partitions and members.
5. **Short storage and runtime answers:** Cover Redis persistence modes, MySQL against Redis, the GIL, and concurrency against parallelism.

The answer bank in `answer.md` adds a likely next question for every concept, and those questions were written for this bank.

## Assumptions

1. **Exact questions:** The ten questions above restate the oral topics on the fuller report. The wording of the interviewer is not confirmed.
2. **Time split:** The report says only that the first half is oral. This entry assumes about 30 minutes for the ten questions and about 30 minutes for coding and your questions.
3. **Coding:** The linked-list problem is not named. This entry assumes a common medium task, such as reversing a list or merging sorted lists, and drills it outside this entry.
4. **Depth:** The level is untagged. This entry assumes that you must give a definition, a mechanism, a number and a failure case for each area.
5. **Project questions:** This entry assumes that you may answer with a design when you have not built that part, as long as you say so first.
6. **Network layers:** The question names no model. This entry assumes that you give the TCP/IP layers first and then map them to the seven OSI layers.
7. **Persistence:** This entry covers how Redis and MySQL survive a crash, and also how an agent stores its state in them.
8. **Concurrency:** This entry covers threads and async code in one process, and also locks and limits across processes.
9. **Memory for long contexts:** This entry treats agent memory as the main reading and also covers the KV cache.
10. **Versions:** The report names no version. This entry assumes recent releases, CPython for the GIL question and InnoDB for MySQL.
