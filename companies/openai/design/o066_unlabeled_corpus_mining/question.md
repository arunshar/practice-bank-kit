# o066: Mine novel data from a large unlabeled corpus

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE (tagged ML system design, data mining and retrieval) | **Level:** not reported | **Round:** onsite system design | **Reported month:** May 2026 | **Mentions:** 1 (labeled a single report)

**Source:** a reported OpenAI interview (May 2026). The source gives the two jobs, one variant on medical data and the skill that the round tests. It says that the detailed specification is unknown. Treat every detail beyond the Problem section and variant 1 as a practice assumption.

## Problem

You have a huge collection of data, and nobody has labeled it. Design an ML system that does two jobs:

1. **Novelty mining:** Find the information in the collection that is new and unique.
2. **Object search:** Find the images that contain particular objects that someone cares about.

The report gives only this core task. It does not define "new" or "unique", and it does not say who names the objects. Settle these points with the interviewer before you draw anything. The source names this step as the core skill: say what "novel" or "useful" means, and then build the filtering and the retrieval around that definition.

## Examples

The source gives no examples. I wrote these cases to fix the expected behavior.

| Case | Input | Expected result |
|---|---|---|
| Exact copy | An image has the same bytes as one that the team already owns. | It is not novel. |
| Edited copy | An image is a resized and recompressed copy of an owned image. | It is not novel. |
| New kind of scene | The team owns no pictures of tidal turbines, and the corpus holds 4,000 from many sources. | A varied subset is returned as novel. |
| Broken file | An image is random static and looks like nothing else. | It is far from everything, but it is rejected as junk. |
| Small object | The target is a fire hydrant, and it fills 1% of a street photo. | The photo is found, and a box shows the hydrant. |
| Look-alike | The target is a fire hydrant, and the photo shows a red post. | The photo is rejected. |

## Constraints

- **Labels:** The corpus starts with no labels.
- **Size:** The corpus is very large. The report gives no number.
- **Not specified:** The report gives no label budget, compute budget, deadline, accuracy target or list of objects. Ask for them or propose your own.

## Variants

The source reports the first variant. I wrote the other four for practice.

1. **Medical corpus (reported):** The corpus holds a large amount of medical data. Design a system that mines effective, high-signal training examples from it. The source does not say what the data looks like or what "effective" means.
2. **Text corpus:** The corpus holds documents, and "new information" means facts that the reference documents do not state.
3. **No reference set:** The team owns no earlier data, so novelty has nothing to be compared with.
4. **Closed list of objects:** The team needs the same 1,000 objects forever, and new objects are rare.
5. **Video corpus:** The items are long videos, and nearby frames are almost identical.

## Follow-ups

The source reports no follow-ups. I wrote these likely probes.

1. How do you tell a novel image from a broken one?
2. The object appears in 1 of every 100,000 images. How do you find your first positive examples?
3. How do you estimate recall when nobody knows how many positives exist?
4. Why not run a detector or a vision-language model on every image?
5. The object is tiny. What changes?
6. How do you prove that the mined data is worth more than random data?
7. What changes when you upgrade a model that the whole system depends on?
8. The corpus grows by 10 million images per day. How do you keep up?
9. Your label budget is cut from 10,000 to 500 per object. What do you do?
10. What goes wrong if the miner's own output trains the next miner?
11. In the medical variant, how do you tell a hard and useful example from a wrong one?

## Assumptions

Each choice settles a point that the source leaves open. They belong to the image version, and `answer.md` states the separate assumptions of the medical variant.

1. **Purpose:** The mined data will train and test vision models. This purpose decides what "useful" means.
2. **Corpus:** There are 5 billion images, averaging 200 KB. Some have a caption or nearby text. The corpus grows by 10 million images per day.
3. **Reference set:** The team already owns 500 million images. "New" means new compared with this set.
4. **New:** An image is new when no owned image shows nearly the same content.
5. **Unique:** The returned images are also different from each other. Many copies of one new thing count once.
6. **Valid:** Broken files, spam and blank images are never novel.
7. **Novelty output:** One run returns a ranked set of 1 million images.
8. **Object request:** A user names an object with text, with 5 to 50 example images, or with both. New objects arrive every week.
9. **Rarity:** A typical target appears in 1 of every 100,000 unique images.
10. **Label budget:** People can make 10,000 judgments per object and 5,000 judgments for novelty.
11. **Quality target:** Returned object images reach at least 95% precision. Recall is as high as possible, and it is reported with its uncertainty.
12. **Latency:** A quick search answers in under 1 second. A full mining job may take one day.
13. **Rights:** The team may process the corpus, and each image carries its source and license.
14. **Out of scope:** Crawling the web, training the final model and identifying individual people are out of scope.
