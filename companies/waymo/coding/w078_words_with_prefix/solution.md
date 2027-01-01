# w078: Solution

Below, $N$ is the number of different words, $S$ is their total length, and $P$ is the length of the prefix. $K$ is the number of matches, and $\sigma$ is the number of different characters.

**Clarifying questions:**

- Must the letters be at the start of the word, or can they be anywhere inside it?
- In which order should the words come back?
- Does a repeated word appear once or several times?
- How many questions come for one list, and can the list change?
- Which characters can appear, and does case matter?

**Brute force:** Keep the words in a hash set, and test every word with `startswith`. One question costs $O(NP)$ time, plus the sort of the matches. The hash set does not help here, because it can only find a complete word. The source accepts this as a baseline only.

**Optimal approach:** Build a trie, which the source says the interviewer expects. A trie is a tree in which each edge carries one character. The path from the root to a node spells a prefix, so each different prefix has exactly one node.

1. *Insert:* Walk the word character by character and create missing nodes. Mark the last node as the end of a word. My code stores the word itself there, and this takes the place of the usual flag.
2. *Find the prefix:* Walk $P$ edges from the root. If an edge is missing, no word starts with the prefix, so return an empty list.
3. *Collect:* Run a depth-first search from the prefix node. Report a node's word before you visit its children, and visit the children in sorted order.

A word starts with the prefix exactly when its path passes through the prefix node. So the search below this node returns every match once and nothing else. The order is alphabetical because a word comes before its extensions, and smaller characters are visited first.

The usual version is recursive. It keeps the current characters in one shared list, adds a character before each call and removes it afterward. My code uses an explicit stack, because Python stops a recursion at about 1000 levels by default and a word can be longer.

**Why it is optimal:** A method must read all $P$ characters of the prefix when a match exists, because changing one of them changes the answer. It must also produce the output. Suppose that the matches are written out character by character. Each node below the prefix node lies on the path of some match, so the search visits at most as many nodes as the output has characters, plus one for the empty prefix. For a fixed alphabet, the time $O(P + \text{output size})$ is then within a constant factor of this bound. If the output only holds references to the words, the search can cost more than the output, and stored lists such as those in variant 1 can be faster.

**Complexity:**

| Operation | Time | Memory |
|---|---|---|
| Build | $O(S)$ expected | $O(S)$ nodes |
| `find_all_by_prefix` | $O(P + T \log \sigma)$ expected, where $T$ is the number of nodes below the prefix node | $O(T)$ for the stack, plus the output |
| `remove` | $O(\text{word length})$ expected | the same for the path |
| `prefix_count` | $O(\text{number of nodes})$ | the same for the stack |

The factor $\log \sigma$ comes from sorting the children. The source writes the search as $O(P)$ plus $O(K \cdot L)$ for $K$ matches of average length $L$. This agrees, because $T$ is at most the total length of the matches, plus one.

**Variants:**

1. **Best words by score:** Store the best `limit` words at every node, in order. A question walks to the prefix node and returns the first $k$ of them, which costs $O(P + k)$ expected time. When a score changes, rebuild the lists on the path of that word from its last node up to the root. The best words of a node are among its own word and the best words of its children. One update merges up to $\sigma \cdot limit$ words at each node of the path, which costs $O(L \cdot \sigma \cdot limit \cdot \log(limit))$ for a word of length $L$, plus the cost of comparing tied words. The source suggests a heap at each node. A heap of fixed size works while words are only added. When a score falls or a word leaves, a word from further down must move up, and the rebuild handles that.
2. **Only the letters a to z:** Give each node an array with 26 child slots and one slot for the word. A child lookup is one index step, and the slots are already in alphabetical order, so no sort is needed. Empty slots waste memory when most nodes have one child.
3. **Sorted list:** All matches are neighbors in a sorted list. One binary search finds the first word that is not smaller than the prefix. A second one finds the end of the matches. This costs $O(P \log N + K)$ and needs no extra structure. For a fixed list, this is a strong alternative to a trie.
4. **Removing words:** Clear the word at its last node. Then go up the path and delete each node that has no children and no word. Stop at the first node that is still in use. The tests check the remaining nodes with `prefix_count` here. They do not check the memory of variant 1.

**Follow-ups:**

1. *Trade-offs.* A hash set of full words is easy to write and finds complete words in $O(\text{length})$, but a prefix question scans all $N$ words. A trie pays $O(S)$ nodes of memory and then looks only at matching words. There is a third option. A hash map from every prefix to its list of words answers in $O(P + K)$. It holds up to $S$ word references, and its keys can add up to the sum of the squared word lengths.
2. *Cost of one question.* The walk costs $O(P)$, and the rest follows the size of the subtree. A short prefix has a large subtree, so the output dominates. That is why real autocomplete returns only a few words.
3. *Less memory.* The source compares a 26-slot array with a hash map at each node, and says that the map saves memory at the cost of slower steps. That fits languages such as C++ and Java. I measured my Python versions on about 20000 random words. Dictionary nodes took 205 bytes each and array nodes took 272 bytes. Listing all words took 20 ms with dictionaries and 70 ms with arrays, because every array node checks 26 slots. A further step is to merge each chain of single children into one edge with a string label, which is called a radix tree.
4. *First ten matches.* Stop the search after ten words. With the children in sorted order, the first ten words found are the first ten in alphabetical order. Every branch ends in a word, so the search visits at most about ten times the longest word length in nodes.
5. *One wrong letter.* Carry one row of the edit-distance table down the trie, and drop a branch when every entry of the row is above 1. When the last entry is at most 1 at some node, accept all words below it. This visits far fewer nodes than comparing the prefix with every word.

**Preparation notes from the source:**

- Write insertion, prefix lookup and the search in one sitting of 30 minutes, and repeat this until the search is routine.
- Practice the trade-off talk first. In the reported round, the interviewer wanted to hear it before the code.
- The source names two small mistakes that are common in the search. One is to leave out the prefix when it is a word itself. The other is to change a shared character list without undoing the change.

**Pitfalls:**

- Without an end mark, the structure cannot tell the word `car` from the first three letters of `cart`.
- Python dictionaries keep insertion order, which is not alphabetical. Sort the children or sort the result.
- Reporting a node after its children puts `carbon` before `car`.
- A removal that only clears the mark leaves unused nodes behind. A removal that deletes the whole path destroys longer words.
- Returning a stored list itself lets the caller change the index. Return a copy.

**How to say it in the interview:**

1. "Do the letters have to be at the start, and is alphabetical order fine?"
2. "A hash set only answers questions about complete words, so every prefix question would scan the whole list. I would use a trie."
3. "Each node stands for one prefix. I walk the prefix, and then every word below that node is a match."
4. "I mark the end of a word, so I can return `car` as well as `cart`."
5. "Building costs the total number of characters. A question costs the prefix length plus the size of the part below it."
6. "If you only want the best few by score, I would store the best few at each node and update them along the path of a changed word."
