# s039: Sizes of connected foreground regions in a binary image (solution)

The source says that both depth-first and breadth-first search solve the task, and that the candidate rewrote a recursive version with a queue. It shows no code, so the code and the proofs here are my own work.

**Clarifying questions:**

- Do pixels join only through sides, or also through corners? The source says only sides.
- What should an empty image return? I assume an empty list.
- How large can the image be, and can one region fill it? This decides whether recursion is safe.
- May I change the image? I assume no, so I keep a separate table of visited pixels.
- Should I check for uneven rows and other values? My code raises an error for both.

**Brute force:** Give every foreground pixel its own number, which is its position in reading order. Then sweep the image again and again, and let each pixel take the smallest number among itself and its neighbors. Stop when nothing changes, and count the pixels for each number. For $R$ rows and $C$ columns, one sweep costs $O(RC)$. A long winding region can need about as many sweeps as it has pixels, so the worst case is $O((RC)^2)$.

**Optimal approach:** One search per region is enough. Scan the image from top to bottom and from left to right. When the scan meets a foreground pixel that is not yet visited, this pixel starts a new region. Explore the whole region with a queue, mark every pixel that you reach, and append the number of pixels to the answer. Then continue the scan.

The key insight is that the scan and the search share one table of visited pixels. The scan finds the first pixel of each region, and the marks stop it from counting the same region again.

Mark a pixel when it enters the queue. If you mark it only when it leaves, two neighbors can both add it, and the size comes out too large.

The Python code uses a list as the queue and loops over it while it grows. The final length of the list is the region size.

**Why it is optimal:** Take an image with only background, whose answer is the empty list. Suppose a correct algorithm skips one pixel of this image. If that pixel were foreground, the algorithm would see the same values and still return the empty list, but the right answer would be `[1]`. So a correct algorithm must read all $RC$ pixels of this image, and the $O(RC)$ running time matches that bound.

**Complexity:** Each pixel enters the queue at most once and checks four neighbors, so the time is $O(RC)$. The visited table and the queue take $O(RC)$ space in the worst case.

The signature in the source is C#. This C# version follows the same steps for valid input. I have not compiled or run it.

```csharp
using System.Collections.Generic;

public static class Regions
{
    public static int[] GetRegionSizes(int[][] image)
    {
        var sizes = new List<int>();
        if (image.Length == 0) return sizes.ToArray();
        int rows = image.Length, cols = image[0].Length;
        var seen = new bool[rows, cols];
        int[] dr = { -1, 1, 0, 0 };
        int[] dc = { 0, 0, -1, 1 };
        for (int r = 0; r < rows; r++)
        {
            for (int c = 0; c < cols; c++)
            {
                if (image[r][c] == 0 || seen[r, c]) continue;
                int size = 0;
                var queue = new Queue<(int Row, int Col)>();
                seen[r, c] = true;
                queue.Enqueue((r, c));
                while (queue.Count > 0)
                {
                    var (row, col) = queue.Dequeue();
                    size++;
                    for (int k = 0; k < 4; k++)
                    {
                        int nr = row + dr[k], nc = col + dc[k];
                        if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
                        if (image[nr][nc] == 0 || seen[nr, nc]) continue;
                        seen[nr, nc] = true;
                        queue.Enqueue((nr, nc));
                    }
                }
                sizes.Add(size);
            }
        }
        return sizes.ToArray();
    }
}
```

**Variants:**

1. **Self-calling version:** This is recursive depth-first search. A call returns 0 for a pixel that is outside, background or visited. Otherwise it marks the pixel and returns 1 plus the results of its four neighbors. The time is $O(RC)$. The call depth can reach the size of the region, so the code accepts at most 400 pixels.
2. **Corners also join pixels:** Use eight steps where the base problem uses four. The rest of the code, the time and the space stay the same.
3. **Rows arrive one at a time:** Keep one label per column for the previous row, and use union-find over the labels.
   - A pixel with no foreground above it or to its left gets the next new label. Otherwise it takes the label of that neighbor. When both neighbors exist and their labels differ, join the two groups.
   - The smaller label stays as the root of a joined group. The first pixel of a region has no foreground above or to its left, so it gets a new label, and every later label in the region is larger. The roots in increasing order therefore give the required order.
   - The memory is $O(C + L)$, where $L$ is the number of labels handed out. $L$ can be larger than the number of regions, because some labels are joined later. An extra step that renumbers the live labels after each row would remove this waste.
   - Path halving keeps each lookup at $O(\log L)$ amortized time, so the total time is $O(RC \log L)$ at most.

**Follow-ups:**

1. **What is wrong with a recursive depth-first search, and how would you fix it?** Every pixel on the current path holds a stack frame, and one region can put all of its pixels on that path. A large image can therefore use up the call stack. In my run with Python 3.14 and the default limit of 1000, a plain recursive version failed on an all-foreground image of 32 by 32 pixels. In .NET, a stack overflow ends the process, and a `try` block cannot catch it. The fix is an explicit queue or an explicit stack, because its memory comes from the heap. The worst-case space is still $O(RC)$, so the fix changes where the memory lives. A larger recursion limit or a thread with a larger stack only moves the failure to a larger image.
2. **Why do the sizes come out in the required order without a sort?** The scan reads pixels in the required order, and it starts a region at the first pixel of that region that it reads. The search finishes the region and appends its size before the scan moves on. So the sizes are appended in the order of the first pixels.
3. **May you change the input image, and what would that save?** With permission, I can set each visited pixel to 0 and drop the visited table. The queue can still grow with the region, so the worst-case space is not constant. The change destroys the caller's data, and it is unsafe when another thread reads the image. I ask first.
4. **How would you return the sizes when the image is split over many machines?** Each machine labels its own tile. For each label it reports the size and the first pixel in the coordinates of the full image. It also reports the labels along its border. A merge step joins labels that touch across a border, adds their sizes and keeps the earliest first pixel. A final sort by first pixel gives the order, because the tiles do not finish in reading order.
5. **Which tests would you write first?** The source names three cases: an empty image, an all-foreground image and pixels that touch only at corners. I add an image where the size order and the reading order differ, a U shape whose arms join late, and a long winding path. Then I compare with the brute force on small random images.

**Pitfalls:**

- Marking a pixel when it leaves the queue can count it twice.
- An index of -1 does not fail in Python. It reads the other end of the list, so a missing lower-bound check joins opposite edges.
- `image[0]` fails when the image has no rows, so handle that case first.
- Building the visited table as `[[False] * cols] * rows` makes every row the same list.
- Using `queue.pop(0)` on a Python list costs linear time per call. Use `collections.deque`, or loop over the growing list as the code does.
- In the rows variant, union by size would lose the reading order, unless each root also stores its smallest label.

**How to say it in the interview:**

1. "I will confirm that only shared sides join pixels, that an empty image gives an empty list, and that I should not change the image."
2. "I scan in reading order. Each unvisited foreground pixel starts a new region, so the sizes come out in the required order."
3. "From that pixel I explore the region with a queue, and I mark each pixel as I add it, so it is counted once."
4. "I could write this as a recursive search, but one region can fill the image and the call stack can overflow. The queue keeps that memory on the heap."
5. "Each pixel is added at most once and checks four neighbors, so time and space are both $O(RC)$. Any correct method has to read every pixel of an all-background image."
6. "I will trace a small image where a small region comes before a larger one, and then check the empty, all-foreground and corner cases."
