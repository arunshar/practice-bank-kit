# n034: Design and partly build an ML configuration system

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** RE, RS, MLE | **Level:** not given | **Round:** research-track option, 55 minutes | **Reported month:** not given | **Mentions:** 3 related discussions | **Frequency tag:** low

**Source:** a reported Anthropic interview (2026, month not shown). Only a two-sentence listing summary was available, and it says that the task details are not documented. The Problem section starts with the reported facts. Everything marked "practice" was written for this bank.

## Problem

**Reported:** Research-track candidates may get this task as one option among several. You design a configuration system for machine learning work and write part of it in code. The system must cover four things.

1. **Schemas:** They define which settings exist and what type each one has.
2. **Inheritance and overrides:** One configuration can build on another and change some of its values.
3. **Validation:** Bad settings are caught.
4. **Reproducibility:** A past run can be repeated from its recorded settings.

The listing also carries the tags config management, ML infrastructure, design and Python.

**Practice version:** A research group launches many training and evaluation jobs. Researchers copy config files, edit them by hand and lose track of what a run used. Typing mistakes sometimes surface only after a large job has started. Design a system that fixes this, from the file that a researcher writes to the record that is stored with each run.

Then implement the core in Python. Write `load(schema, name, files, overrides)`, which returns a typed config and the origin of each value. Also write `config_hash(cfg)`, which identifies the resolved config.

## Examples

The source shows no examples. These practice examples were written for this bank.

```python
files = {
  "base": {"model": {"d_model": 512, "n_heads": 8},
           "optim": {"lr": 3e-4, "warmup_steps": 100},
           "data_manifest": "sha256:ab12", "max_steps": 1000,
           "eval_sets": ["a", "b"]},
  "wide": {"extends": ["base"], "model": {"d_model": 1024}},
  "long": {"extends": ["base"], "max_steps": 5000},
  "exp":  {"extends": ["wide", "long"], "optim": {"lr": 1e-4}, "eval_sets": ["c"]},
}
```

| Call on `exp` | Expected result |
|---|---|
| no overrides | `d_model` 1024 from `wide`, `max_steps` 5000 from `long`, `lr` 0.0001 from `exp`, `warmup_steps` 100 from `base`, `eval_sets` `("c",)` |
| `optim.warmup_steps=200` | `warmup_steps` is 200, and its origin is the override |
| `model.d_modl=9` | an error that names the unknown field and suggests `d_model` |
| `seed=true` | an error, because a boolean is not an integer |
| `model.n_heads=7 optim.warmup_steps=9000` | two errors in one report: 1024 is not divisible by 7, and warmup exceeds 5000 steps |
| `optim.lr=1` and `optim.lr=1.0` | the same hash |
| `run_name=foo` | the same hash as with no override, because a run name does not affect the result |

## Constraints

The source gives only the 55-minute limit and the Python tag. The other constraints are practice choices.

- The round lasts 55 minutes and includes both design and code.
- The code uses Python and its standard library.
- Loading the same files with the same overrides always gives the same result.
- A bad config fails before any accelerator is reserved.
- The practice scale is 500 researchers and about 30,000 trials per day.

## Variants

The source shows no variants. These are practice variants.

1. **Mostly code:** The interviewer skips the platform and asks for the loader, the merge and the validator.
2. **Mostly design:** The interviewer asks for the registry, the launcher and the run record, with only a sketch of the merge.
3. **Sweeps:** One file describes a grid or a random search and expands into many configs.
4. **Repair:** You receive an existing codebase that passes untyped dictionaries around, and you must move it to typed configs.

## Follow-ups

The source shows no follow-ups. These are practice follow-ups.

1. Two parents set the same field. Which one wins, and how does the user find out?
2. An experiment changes the optimizer from AdamW to SGD. What happens to the inherited AdamW settings?
3. How do you add, rename or remove a field without breaking old runs?
4. Does the same config hash guarantee the same model weights?
5. Which settings may change when a job resumes from a checkpoint?
6. How do you handle secrets, file paths and cluster-specific settings?
7. How would you support sweeps with thousands of trials?
8. Should a config file be able to contain Python code?
9. What can validation not catch?

## Assumptions

- **Amount of code:** The source does not say how much code is expected. I assume about 20 minutes of design and 25 minutes of code, and I would confirm the split first.
- **File format:** Files are plain data. The code takes parsed dictionaries, so YAML or JSON can sit in front of it.
- **Inheritance rule:** `extends` holds an ordered list of parents. Every ancestor is applied once and before its descendants. Later parents win over earlier ones where that rule leaves a choice.
- **Merge rule:** Maps merge key by key. Lists and scalars replace the old value. `"$replace": true` inside a map discards the inherited map.
- **Override syntax:** An override is `dotted.path=value`. The value is read as JSON, and a bare word that is not JSON becomes a string.
- **Precedence:** Schema defaults are lowest, then parents, then the file itself, then command-line overrides from left to right.
- **Unknown fields:** They are always errors.
- **Type conversion:** An integer is accepted for a float field. No other conversion happens.
- **Meaning of reproducible:** The system guarantees that a run can be launched again with identical recorded inputs. Bitwise equal weights are a stronger and optional mode.
- **Model learning:** A configuration system needs no learned model. The answer adds one only as an optional adviser.
