# n001: Apply JSON transformation pipelines to a folder of images

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, MLE and Infra Eng, level not given, round phone screen and onsite coding (55 minutes), reported Oct 2026, difficulty medium, mentions 21.

**Source:** a reported Anthropic interview (Oct 2026). The question page was available, but its approach panel and three follow-up answers were collapsed.

## Problem

You have a folder of images and a folder of JSON files. Each JSON file describes a pipeline, which is a list of image steps to run in order. Write one output file for every pair of image and pipeline.

The absolute paths of four folders are given:

| Folder | Use |
|---|---|
| `small_images/` | The images that check whether your output is correct |
| `big_images/` | The images that check whether your code is fast |
| `transformations/` | The JSON pipelines |
| `out/` | The place for your results |

Write this function:

```python
def process_images(
    image_dir: str,
    transformation_dir: str,
    output_dir: str,
    get_output_path: Callable[[str, str], str],
) -> None
```

`get_output_path(image_name, json_name)` is supplied, and it returns the absolute path of the output for that pair. The function returns nothing, because the grader reads the files on disk.

There are six kinds of step:

| Type | Other accepted name | Parameter |
|---|---|---|
| `grayscale` | none | none |
| `flip_horizontally` | `flip_horizontal` | none |
| `flip_vertically` | `flip_vertical` | none |
| `scale` | none | `factor`, a float |
| `blur` | none | `radius`, an integer |
| `rotate` | none | `angle`, a float in degrees |

The round has two parts:

1. **Correctness:** Run on the small images and match the expected files. The function here is `process_images_sequential`.
2. **Speed:** Run on the big images within a time limit that a plain sequential program misses. The test program prints the measured time. The function here is `process_images`, with an extra optional `workers` count.

In the real round you use an imaging library such as `pillow` or `scikit-image`, and you may look up its documents online. AI assistants and AI search summaries are not allowed. The interviewer will not teach you the library, so know one of them before the round. The recruiter's note is the same for this problem and for n003 (same_host_web_crawler).

**Practice setup:** This bank needs no installed packages, so the practice file supplies a tiny image library. It has the type `Image`, the functions `load_image` and `save_image`, and one function per kind of step. You write everything above that layer:

- `parse_pipeline(document)` turns one decoded JSON document into a tuple of `Step(name, value)`.
- `apply_step(image, step)` returns the image after one step.
- `process_images_sequential(...)` and `process_images(...)` handle the folders.

## Examples

The source gives only the shape of a JSON file, `{"transformations": [{"type": ..., <param>: ...}, ...]}`. All the examples below are our own, and the tests check each one.

| Input image (rows) | Step | Output (rows) |
|---|---|---|
| `1 2 3`, `4 5 6` | `flip_horizontal` | `3 2 1`, `6 5 4` |
| `1 2 3`, `4 5 6` | `flip_vertical` | `4 5 6`, `1 2 3` |
| `1 2 3`, `4 5 6` | `blur`, radius 1 | `2 3 4`, `3 4 5` |
| `1 2`, `3 4` | `rotate`, angle 90 | `2 4`, `1 3` |
| 3 wide, 2 high | `scale`, factor 0.9 | 2 wide, 1 high |

This document parses to `(Step("grayscale"), Step("flip_vertical"), Step("blur", 2))`:

```json
{"transformations": [
  {"type": "grayscale"},
  {"type": "flip_vertically"},
  {"type": "blur", "radius": 2}
]}
```

With images `one.ppm` and `two.pgm` and pipelines `a.json`, `b.json` and `c.json`, the function writes six files.

## Constraints

- The source gives no image sizes, no folder sizes and no value for the time limit.
- Steps run in the listed order, and the order can change the result.
- One reported sequential run on the big images took about 90 seconds.
- The practice library reads binary PPM and PGM files with 8 bits per channel. Their names end in `.ppm` or `.pgm`.

## Variants

1. **Threads:** Some interviewers ask for threads in part 2. The function is `process_images_threaded`, with the same arguments as `process_images`.
2. **Named library:** Some versions tell you to use `pillow` and list the call for each step. Some name the folders `large_images/` and `output/`, and a `util` module lists the files and builds the output paths. The task is the same. `pillow_solution.py` holds that version.
3. **Dirty set:** A recent full-stack version ran three sets in order, which were small, large and `dirty`. The special cases in the last set were not disclosed. Starter code handled the paths and the ordinary JSON parsing. The report says that the grading looked mainly at how you combine steps and gain speed, and less at input checks. The function here is `process_dirty_images`, which writes every output it can and returns a reason for each pair that has none.

## Follow-ups

1. After the parallel version works, some pipelines turn out to start with the same steps. Reuse the intermediate images, and write the code, because a spoken proposal is not enough. The function is `run_pipelines(image, pipelines, save, run_step=apply_step)`. It calls `save(i, result)` once for each pipeline and returns how many times it called `run_step`.
2. Check that an intermediate image is released once no remaining pipeline needs it.
3. Compare threads with processes. Why would you choose processes here?
4. How many workers do you start? The function is `choose_workers(task_count, cpu_count, free_bytes, bytes_per_worker)`.
5. How do you share decoded images across workers?
6. How many outputs per second can the program reach?
7. How do you spread the work over several machines?
8. What do you do with an image that does not fit in memory?
9. Can the answer be written in Java? A reader of the source asked this, and no answer was shown.

## Assumptions

The source leaves these points open. Each one has a stated choice here, and the tests check the choices that code can show.

- **Pairs:** Every image goes with every JSON file. Names passed to `get_output_path` include the file extension.
- **Files that count:** Images are regular files that end in `.ppm` or `.pgm`, and pipelines end in `.json`. Upper and lower case both match. Other files, folders and names that start with a dot are ignored.
- **Empty input:** An empty image folder or an empty pipeline folder writes nothing. A pipeline with no steps writes an unchanged copy.
- **Folders:** The output folder is created when it is missing. An existing output file is replaced.
- **Output paths:** Two pairs that share one output path raise `ValueError` before any image is written.
- **Scale:** Each new side is `int(side * factor)`, cut toward zero, and is at least 1. The nearest old pixel is used. The factor must be greater than 0. In every part, the practice library raises `ValueError` for a scale that would exceed 200,000,000 pixels.
- **Blur:** The practice library takes the mean of a square with side $2r + 1$. The edge pixel repeats outside the image, and exact halves round up. Radius 0 changes nothing. Pillow's Gaussian blur gives other numbers, so ask which blur the expected files use.
- **Rotate:** Positive angles turn counterclockwise. The canvas keeps its size, and uncovered pixels are black. Any finite angle is allowed.
- **Grayscale:** The result has one channel. An image that is already gray stays the same.
- **JSON checks:** An unknown type, a missing parameter, a text or boolean parameter, NaN, infinity, a negative radius and a fractional radius all raise `ValueError`. A radius of `3.0` counts as 3. Extra fields are ignored. Type names are case-sensitive.
- **Errors in parts 1 and 2:** Broken JSON raises `ValueError`, and this includes JSON that is nested too deeply to read. All JSON files are checked before the first image is written. A damaged image raises `ValueError` in the caller, and outputs that are already written stay.
- **Errors in the dirty set:** The bad cases are our guess. They are damaged images, broken JSON, unknown steps, a scale that would exceed 200,000,000 pixels, and an output that cannot be written. An output folder that cannot be created is not one of these cases, and it still raises `OSError` for the whole run.
- **Workers:** The default is the number of CPUs. A count below 1 raises `ValueError`.
- **Same leading steps:** Two steps are the same when their main names and their parameters are equal. `flip_vertical` and `flip_vertically` are therefore the same step.
