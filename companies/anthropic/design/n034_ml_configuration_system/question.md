# n034: Design and partly build an ML configuration system

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** RE, RS, MLE | **Level:** not given | **Round:** phone or technical screen, 55 minutes. The research-track menu has four to six options, and this is one of them. | **Reported month:** Apr 2026 (last asked) | **Mentions:** 3 related discussions | **Difficulty:** medium | **Frequency label:** low

**Source:** a reported Anthropic interview (Apr 2026). The source gives the expectations of the round, and it says that the full prompt is not documented. Candidates who asked for more detail before the interview did not get it. Everything marked "practice" was written for this bank.

## Problem

**Reported:** You design a configuration system for machine learning work and, in some rounds, write part of it in code. The reported expectations are these.

1. **Composition:** A configuration is built from smaller pieces, through mixins or inheritance.
2. **Overrides:** A user changes single values at the command line or through the API.
3. **Validation:** Every configuration is checked against a schema.
4. **Reproducibility:** You explain what makes it safe to start an old training run again from its frozen configuration, after several weeks and on another node.
5. **Ergonomics against safety:** You weigh short, easy configuration files against strict schemas.

**Two reported formats:** Some candidates had to complete the code of the loader. Others had a discussion and wrote no code. Ask which one you have in the first minute.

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

**For variant 3**, these files and arguments give the results below.

```python
files = {
  "train": {"defaults": [{"model": "small"}, {"optim": "adamw"}],
            "warm": "${optim.warmup_steps}",
            "run_name": "${model.name}-lr${optim.lr}"},
  "model/small": {"name": "small", "d_model": 512,  "d_ff": "${model.d_model}"},
  "model/large": {"name": "large", "d_model": 1024, "d_ff": "${model.d_model}"},
  "optim/adamw": {"lr": 0.0003, "warmup_steps": 100, "betas": [0.9, 0.95]},
  "optim/sgd":   {"lr": 0.1, "warmup_steps": 0},
}
```

| Arguments after `train` | Expected result |
|---|---|
| none | `model.d_ff` 512, `warm` is the integer 100, `run_name` `small-lr0.0003` |
| `optim.lr=0.01 model=large optim=sgd model.d_model=256` | `model.d_ff` 256, `optim` is `{"lr": 0.01, "warmup_steps": 0}`, `run_name` `large-lr0.01` |
| `model=huge` | an error that lists the two options |
| `optim.lrr=1` | an error, because the setting does not exist |

## Constraints

The source gives only the 55-minute limit and the Python tag. The other constraints are practice choices.

- The round lasts 55 minutes. This entry prepares both the design and the code.
- The code uses Python and its standard library.
- Loading the same files with the same overrides always gives the same result.
- A bad config fails before any accelerator is reserved.
- The practice scale is 500 researchers and about 30,000 trials per day.

## Variants

The first two come from the source. The details in them are mine.

1. **Loader code (reported):** You receive a partly written loader and complete it. Expect the merge, the overrides and the validator.
2. **Discussion only (reported):** You write no code. Expect the schema, the launcher, the run record and the trade-offs.

The next three are practice variants.

3. **Groups and references:** Rebuild the composition rules of a well-known configuration library in plain Python. The source recommends this exercise as preparation. Write `compose(files, name, args)`, which returns one resolved dictionary.
   - `defaults` in the main file is an ordered list such as `[{"model": "small"}, {"optim": "adamw"}]`. The entry `{"model": "small"}` loads the file `model/small` under the key `model`. Later entries win.
   - The main file's own values win over its groups, unless the list holds `"_self_"`, which marks another place for them.
   - The argument `model=large` picks another file for the group. The argument `optim.lr=0.01` sets one value that already exists, and value arguments win over all files. A `group=option` argument works only for a group in `defaults`.
   - A text value may hold `${optim.lr}`. It is replaced after all overrides. A value that is only a reference keeps the type of its target.
   - An unknown option, an unknown path, a malformed argument and a cycle of references raise `ValueError`.
4. **Sweeps:** One file describes a grid or a random search and expands into many configs.
5. **Repair:** You receive an existing codebase that passes untyped dictionaries around, and you must move it to typed configs.

## Follow-ups

The source names the first three. The wording is mine, and the others are practice follow-ups.

1. You freeze the configuration of a run today. Somebody wants to start the same run again next month, on another node. What must be true for that to work?
2. Researchers want short files, and you want strict schemas. Where do you draw the line?
3. Compare your design with Hydra, OmegaConf and pydantic-settings. When would you use Pydantic models, and when are plain dataclasses enough?
4. Two parents set the same field. Which one wins, and how does the user find out?
5. An experiment changes the optimizer from AdamW to SGD. What happens to the inherited AdamW settings?
6. How do you add, rename or remove a field without breaking old runs?
7. Does the same config hash guarantee the same model weights?
8. Which settings may change when a job resumes from a checkpoint?
9. How do you handle secrets, file paths and cluster-specific settings?
10. How would you support sweeps with thousands of trials?
11. Should a config file be able to contain Python code?
12. What can validation not catch?

## Assumptions

- **Amount of code:** The source reports rounds with code and rounds without it. I assume about 20 minutes of design and 25 minutes of code, and I would confirm the split first.
- **File format:** Files are plain data. The code takes parsed dictionaries, so YAML or JSON can sit in front of it.
- **Inheritance rule:** `extends` holds an ordered list of parents. A mixin is a parent that sets only a few fields, so it needs no extra rule. Every ancestor is applied once and before its descendants. Later parents win over earlier ones where that rule leaves a choice.
- **Merge rule:** Maps merge key by key. Lists and scalars replace the old value. `"$replace": true` inside a map discards the inherited map.
- **Two composition styles:** The practice version uses `extends`, and variant 3 uses groups. The source accepts mixins or inheritance and does not choose.
- **Override syntax:** An override is `dotted.path=value`. The command line and the API pass the same list of overrides to the same function. The value is read as JSON, and a bare word that is not JSON becomes a string.
- **Precedence:** Schema defaults are lowest, then parents, then the file itself, then command-line overrides from left to right.
- **Unknown fields:** They are always errors.
- **Type conversion:** An integer is accepted for a float field. No other conversion happens.
- **Meaning of reproducible:** The system guarantees that a run can be launched again with identical recorded inputs. Bitwise equal weights are a stronger and optional mode.
- **Model learning:** A configuration system needs no learned model. The answer adds one only as an optional adviser.
