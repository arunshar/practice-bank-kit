# Evaluate a rare-event detector with few labels

Author: Arun Sharma

A water utility has sensors on its pipe network. A model reads each one-hour window of sensor data and gives it a score. A high score means that a pipe leak may have started. Last month produced 1,000,000 windows. Engineers believe that leaks appear in very few of them, perhaps 1 window in 2,000, and nobody knows the true rate.

An engineer needs time to study a window and decide whether it shows a leak. The budget pays for 1,000 labels. The current threshold flags 1,000 windows.

The manager asks two questions. How good is this detector? Is a new version better?

## What to cover

1. Explain why accuracy, and even the ROC curve, can mislead here.
2. Say what happens if you label 1,000 windows chosen at random.
3. Design a better plan for the 1,000 labels, and show how to estimate precision and recall from it.
4. Work through the plan with example counts, including uncertainty.
5. Explain what the plan still cannot tell you, and how you would close that gap.
6. Explain how you would compare the two versions fairly.

## Follow-ups

1. One leak lasts 30 hours and creates 30 positive windows. What changes?
2. Two engineers disagree on some windows. What do you do?
3. How would you choose the alert threshold?
4. How would you evaluate the detector every month without a new large budget?
