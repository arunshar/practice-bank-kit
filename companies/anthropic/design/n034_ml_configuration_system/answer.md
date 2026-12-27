# n034: Design answer

**Short version:** The schema is typed Python, and the config files are plain data. A pure function merges the parent files and the overrides, checks everything, and returns one frozen config with the origin of each value. The launcher stores that resolved config with the code, data and environment identities before it asks for any accelerator. The job reads only the stored copy.

**Status of the task:** The source documents only the four themes. All numbers and rules below are my stated choices, and I would confirm them with the interviewer.

**Suggested pacing for 55 minutes:** Spend 5 minutes on questions, 3 on scale, 12 on the design, 25 on the code, and 10 on reproducibility and follow-ups. Agree on the split early, because the amount of code is unknown.

**Clarify:**

| Question | Why it matters | My default |
|---|---|---|
| Who writes configs, and for which jobs? | This decides how strict the tool can be. | Researchers write them for training, evaluation and sweeps. |
| Is this one repository or many? | A schema that lives beside the code needs no separate version service. | One main repository holds the code and the schemas. |
| What does reproducible mean here? | Identical inputs are cheap, and identical bits are costly. | Every input is recorded. Bitwise equality is an optional mode. |
| Must old runs still launch? | This decides whether schema migrations are needed. | Yes, with their original code and image. |
| How much should I implement? | It sets the time plan. | I write merge, validation, provenance and the hash. |

**Goals, in order:** A silent wrong value is the worst outcome, because it can invalidate a research result without any error. A late failure is second, because it wastes accelerators. Typing speed is third.

**Out of scope:** The scheduler, the metric store and the training loop already exist. This system hands them a validated record.

**Scale:** These inputs are assumptions.

- **Trials:** 500 researchers make 10 submissions each, so there are 5,000 submissions per day. Suppose 10% are sweeps of 50 trials. The total is 4,500 + 500 x 50 = 29,500 trials per day.
- **Rate:** 29,500 / 86,400 is about 0.34 trials per second. A peak of 10 times the average is about 3.4 per second.
- **Storage:** A resolved config with origins takes about 20 KB. That gives 590 MB per day and about 215 GB per year before compression.
- **Startup reads:** A job with 10,000 processes would read 10,000 x 20 KB = 200 MB in a burst. One process reads the record and broadcasts it, so the store sees one read.
- **Cost of a late error:** Suppose 1,024 GPUs spend 20 minutes starting before a typing mistake appears. The loss is 1,024 x 20 / 60, or about 341 GPU hours.

**What the numbers say:** The load fits one PostgreSQL primary with a standby, plus an object store. The hard part is correctness, so I spend the time on merge rules, validation and identity.

**API:**

Researchers use a command line, and the launcher uses the same library.

```text
cfg show    exp.yaml [a.b=v ...]     print the resolved config
cfg explain exp.yaml optim.lr        print the value and every layer that set it
cfg check   exp.yaml                 validate, and exit nonzero on any error
cfg diff    RUN_A RUN_B              compare two resolved configs by field
cfg launch  exp.yaml [a.b=v ...]     validate, record, then submit
cfg rerun   RUN_ID [a.b=v ...]       start from a stored record
```

```text
load(schema, name, files, overrides) -> (config, origins)   raises ConfigError
config_hash(config, schema_version)  -> hex string

POST /runs         {idempotency_key, resolved_config, origins, code, image, data}
                   -> {run_id, config_hash}
GET  /runs/{id}    -> the full immutable record
GET  /runs?config_hash=...           -> runs with the same semantic config
```

**One rule for the API:** `load` is a pure function of its arguments. It reads no clock, no environment variable and no network. The same inputs therefore always give the same output, and unit tests need no mocks. `cfg explain` needs the full history of a field, so it keeps a list of layers. The code below stores only the winner.

**Data model:**

**Authoring layer:** These files live in Git and go through code review.

- **Schema:** Frozen dataclasses give each field a name, a type, an optional default and metadata. The metadata says whether the field affects the result and whether it may change on resume.
- **Config file:** It holds plain data and an optional `extends` list.

**Record layer:** These rows never change after they are written.

```text
configs(config_hash PK, schema_version, semantic_json, created_at)

runs(run_id PK, idempotency_key UNIQUE, config_hash FK,
     full_config_json, origins_json, source_files_uri, overrides[],
     git_commit, dirty_patch_uri, image_digest, lockfile_hash,
     data_manifest_hash, tokenizer_hash, init_checkpoint_hash,
     hardware_type, world_size, parent_run_id, sweep_id, user_id, created_at)

run_events(run_id, seq, kind, payload, at)     status changes and resumes
```

**Two views of one config:** `config_hash` covers only the fields that affect the result. `full_config_json` keeps everything, including the run name and logging interval. Status goes to `run_events`, so the run row stays immutable.

**Architecture:**

```text
 Git: schemas + config files        command-line overrides
              |                              |
              +-------------+----------------+
                            v
                 +---------------------+
                 | load(): pure library|  order files -> merge -> typed build
                 | same code everywhere|  -> cross-field checks -> freeze
                 +----------+----------+
              editor and CI |  launcher
                            v
                 +---------------------+     +---------------------------+
                 | Preflight           |<--->| data catalog, checkpoints,|
                 | outside facts       |     | quota, image registry     |
                 +----------+----------+     +---------------------------+
                            v
                 +---------------------+     +---------------------------+
                 | Run registry        |---->| object store: files, patch|
                 | (PostgreSQL)        |     +---------------------------+
                 +----------+----------+
                            | run_id
                            v
                 +---------------------+
                 | Scheduler -> job    |  rank 0 reads the record, broadcasts it,
                 |                     |  and all ranks compare its hash
                 +---------------------+
```

**The path of one launch:**

1. The library resolves and checks the config on the researcher's machine.
2. The launcher resolves it again from the recorded commit, plus any saved patch, and compares the two hashes. A mismatch stops the launch.
3. Preflight confirms outside facts. For example, the data manifest and the starting checkpoint must exist.
4. The registry writes the record. Only then does the scheduler receive the run ID.
5. The job reads the record by run ID. It never reads the original files again, so a later edit cannot change a queued job.

**ML framing:** This is infrastructure for ML, so the main path has no learned model. The usual ML design headings still apply in this way.

| Heading | Answer for this system |
|---|---|
| Framing | The task is deterministic checking. An optional model predicts whether a valid config will run out of memory. |
| Labels | The label comes from job exit reasons: out of memory or not. Cancelled and preempted jobs are left out. |
| Features | They include parameter count, batch size, sequence length, precision, parallel layout and memory per device. |
| Baseline | An analytic memory formula adds weights, gradients, optimizer state and an activation estimate. |
| Model | Gradient-boosted trees predict the error of the formula. I would add them only if they beat it. |
| Offline metrics | I measure precision and recall for memory failures on a later time period, split by model family. |
| Online metrics | I track GPU hours lost to startup failures, the share of launches rejected in preflight, and time from edit to first step. |
| Serving | The adviser runs in preflight with a 200 ms limit. A timeout means no advice, and the launch continues. |
| Feedback loop | A warning changes what people launch, so failures that were avoided never become labels. I log each warning and the choice that followed. |
| Safety | The adviser only warns. Hard rules alone can block, because a wrong prediction should not stop research. |

**Safety of the main path:** Some settings matter beyond cost. Examples are turning off an evaluation, using restricted data or raising a spending limit. These fields carry a `protected` mark, and a change needs a recorded approval from the owner. The check runs in the launcher, because a user can skip a check on a laptop.

**Deep dives:**

### 1. The core code

I ran this code with Python 3 against the practice examples in `question.md` and extra error cases, such as an integer beyond the float range, a boolean key and a list of nested sections. In the interview I would write it in this order: schema, `merge`, `build`, `load`, then the hash. Cycle detection, suggestions and `$replace` come last.

```python
import difflib, hashlib, json, math, types
from dataclasses import MISSING, dataclass, field, fields, is_dataclass
from typing import Literal, Union, get_args, get_origin, get_type_hints

class ConfigError(Exception):
    """Holds every problem found, so the user fixes them in one pass."""
    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))

# ---------- 1. The schema is ordinary typed Python ----------
@dataclass(frozen=True)
class ModelCfg:
    d_model: int
    n_heads: int
    n_layers: int = 2
    dropout: float = 0.0

@dataclass(frozen=True)
class OptimCfg:
    lr: float                              # no default, so it is required
    name: Literal["adamw", "sgd"] = "adamw"
    warmup_steps: int = 0

@dataclass(frozen=True)
class TrainCfg:
    model: ModelCfg
    optim: OptimCfg
    data_manifest: str
    max_steps: int
    seed: int = 0
    eval_sets: tuple[str, ...] = ()
    run_name: str = field(default="", metadata={"semantic": False})

    def check(self):                       # rules that span several fields
        m, o = self.model, self.optim
        for path, v in [("model.d_model", m.d_model), ("model.n_heads", m.n_heads),
                        ("model.n_layers", m.n_layers), ("max_steps", self.max_steps)]:
            if v <= 0:
                yield f"{path}: {v} must be positive"
        if not 0 <= m.dropout < 1:
            yield f"model.dropout: {m.dropout} must be in [0, 1)"
        if m.n_heads > 0 and m.d_model % m.n_heads:
            yield f"model.d_model: {m.d_model} is not divisible by n_heads {m.n_heads}"
        if o.lr <= 0:
            yield f"optim.lr: {o.lr} must be positive"
        if o.warmup_steps < 0:
            yield f"optim.warmup_steps: {o.warmup_steps} must not be negative"
        if o.warmup_steps > self.max_steps:
            yield f"optim.warmup_steps: {o.warmup_steps} exceeds max_steps {self.max_steps}"

# ---------- 2. Inheritance, overrides and provenance ----------
def linearize(name, files):
    """Return each ancestor once, always before its descendants."""
    order, state = [], {}
    def visit(n, trail):
        if state.get(n) == "done":
            return
        if state.get(n) == "open":
            raise ConfigError(["extends cycle: " + " -> ".join(trail + (n,))])
        if n not in files:
            raise ConfigError([f"unknown config file: {n}"])
        state[n] = "open"
        parents = files[n].get("extends", [])
        if not isinstance(parents, list):
            raise ConfigError([f"{n}: extends must be a list, got {parents!r}"])
        for parent in parents:
            visit(parent, trail + (n,))
        state[n] = "done"
        order.append(n)
    visit(name, ())
    return order

def merge(base, layer, source, origin, path=""):
    """Maps merge by key. Lists and scalars replace. Return a new dict."""
    out = dict(base)
    for key, value in layer.items():
        here = f"{path}{key}"
        if isinstance(value, dict):
            replace = value.get("$replace", False)
            body = {k: v for k, v in value.items() if k != "$replace"}
            old = out.get(key)
            if replace or not isinstance(old, dict):
                forget(origin, here)
                old = {}
            out[key] = merge(old, body, source, origin, here + ".")
        else:
            forget(origin, here)
            out[key] = value
            origin[here] = source
    return out

def forget(origin, path):
    for p in [p for p in origin if p == path or p.startswith(path + ".")]:
        del origin[p]

def parse_override(text):
    path, eq, raw = text.partition("=")
    if not eq or not all(path.split(".")):
        raise ConfigError([f"override {text!r} must look like a.b=value"])
    try:
        value = json.loads(raw)
    except ValueError:                     # not JSON, or an integer too long to parse
        value = raw                        # a bare word is a string
    for key in reversed(path.split(".")):
        value = {key: value}
    return value

# ---------- 3. Typed build that reports every error with its origin ----------
def build(tp, value, path, origin, problems):
    def bad(message):
        source = origin.get(path.split("[")[0])   # a list has one origin for all items
        problems.append(f"{path}: {message}" + (f" (set in {source})" if source else ""))

    kind = get_origin(tp)
    if is_dataclass(tp):
        if not isinstance(value, dict):
            return bad(f"expected a section, got {value!r}")
        hints = get_type_hints(tp)
        prefix = path + "." if path else ""
        for key in sorted(map(str, value.keys() - hints.keys())):   # YAML can give a bool key
            near = difflib.get_close_matches(key, hints, 1)
            source = origin.get(prefix + key)
            problems.append(f"{prefix}{key}: unknown field"
                            + (f", did you mean {near[0]!r}?" if near else "")
                            + (f" (set in {source})" if source else ""))
        kwargs = {}
        before = len(problems)
        for f in fields(tp):
            if f.name in value:
                kwargs[f.name] = build(hints[f.name], value[f.name],
                                       prefix + f.name, origin, problems)
            elif f.default is MISSING and f.default_factory is MISSING:
                problems.append(f"{prefix}{f.name}: required field is missing")
        return tp(**kwargs) if len(problems) == before else None
    if kind is Literal:
        ok = any(type(a) is type(value) and a == value for a in get_args(tp))
        return value if ok else bad(f"{value!r} is not one of {get_args(tp)}")
    if kind in (Union, types.UnionType):   # only Optional[T] is supported
        inner = next(a for a in get_args(tp) if a is not type(None))
        return None if value is None else build(inner, value, path, origin, problems)
    if kind is tuple:                      # only tuple[T, ...] is supported
        if not isinstance(value, list):
            return bad(f"expected a list, got {value!r}")
        return tuple(build(get_args(tp)[0], v, f"{path}[{i}]", origin, problems)
                     for i, v in enumerate(value))
    if tp is float and type(value) in (int, float):
        try:
            number = float(value) + 0.0    # 1 and 1.0 must hash the same, and so must -0.0 and 0.0
        except OverflowError:              # an integer beyond the float range
            number = math.inf
        return number if math.isfinite(number) else bad("the number must be finite")
    if tp is not float and type(value) is tp:   # type() keeps True out of int
        return value
    return bad(f"expected {tp.__name__}, got {value!r}")

def load(schema, name, files, overrides=()):
    tree, origin = {}, {}
    for n in linearize(name, files):
        layer = {k: v for k, v in files[n].items() if k != "extends"}
        tree = merge(tree, layer, n, origin)
    for text in overrides:
        tree = merge(tree, parse_override(text), f"override {text}", origin)
    problems = []
    cfg = build(schema, tree, "", origin, problems)
    if not problems:
        problems = list(cfg.check())
    if problems:
        raise ConfigError(problems)
    return cfg, origin

# ---------- 4. Identity ----------
def semantic(v):
    if is_dataclass(v):
        return {f.name: semantic(getattr(v, f.name))
                for f in fields(v) if f.metadata.get("semantic", True)}
    return [semantic(x) for x in v] if isinstance(v, tuple) else v

def config_hash(cfg, schema_version=1):
    body = {"schema_version": schema_version, "config": semantic(cfg)}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()
```

**Cost:** With F files of at most N fields each, the merge copies the maps that it touches and scans the origins. The worst case is about O(F x N^2) because of the simple `forget` scan. With 10 files and 500 fields this is at most 2.5 million small steps. A tree of origins would remove the scan if configs grew much larger.

**Limits I would say out loud:** The builder supports only `Optional`, `Literal`, `tuple[T, ...]`, nested dataclasses and basic types. A parser in front of it must reject duplicate keys, because a Python dictionary keeps only the last one. An override that looks like JSON is read as JSON, so the text run name `123` must be written as `run_name="123"` with the quotes protected from the shell. In production I would compare this code with an existing library such as Pydantic before I maintained my own type checker.

### 2. Inheritance rules

**Order:** `exp` extends `wide` and `long`, and both extend `base`. A naive loader resolves each parent fully and merges the results. It would apply `base` again through `long`, and `base` would undo the `d_model` set by `wide`. My loader applies each ancestor once, in the order `base`, `wide`, `long`, `exp`, so 1024 survives.

**Parents that disagree:** The later parent in the list normally wins. The one exception is a parent that is also an ancestor of an earlier parent, because ancestors always come first. `cfg check` prints a warning when two unrelated parents set the same field to different values and the child does not settle it.

**Lists:** A list replaces the inherited list. Joining lists looks handy, but then a child cannot remove an item. Named maps work better when children must add or drop single items.

**Changing the optimizer:** Suppose the base uses AdamW with `betas`, and a child selects SGD. A plain merge keeps `betas`. The full design gives each optimizer its own dataclass and uses `name` to choose among them. The stale `betas` is then an unknown field for SGD, and the error suggests `"$replace": true`. The short code above has one shared `OptimCfg`, so it would not notice this case.

**Depth:** I warn beyond three levels. Deep chains hide where a value comes from, and `cfg explain` helps but does not remove the problem.

### 3. Validation in four layers

| Layer | Example | Where it runs |
|---|---|---|
| Shape and type | `d_modl` is unknown, or `seed` is a boolean | editor, CI, launcher |
| Rules across fields | `d_model` divides by `n_heads`, and warmup fits in the run | editor, CI, launcher |
| Outside facts | the data manifest exists, and the user may read it | launcher preflight |
| Short trial | the model builds, and one tiny step gives a finite loss | one small worker |

**Error reports:** The builder collects every type error before it stops, and each message names the path. When a file or an override set the value, a type error also names that layer. A missing field and a cross-field rule have no single layer to name, so `cfg check` would list the origins of the fields involved. Rules across fields run only after the types pass, because they would crash on wrong types.

**Strictness:** An unknown field is always an error. If the system ignored `warmup_step=500`, the run would use the default warmup and the researcher would draw a false conclusion.

**CI:** Every config file under active use is resolved on each pull request. A change to `base` prints the resolved difference for each file that depends on it, so a reviewer sees the full effect.

**A limit of validation:** A value can be valid and still have no effect. Validation checks form and known rules. It cannot prove that a setting changes training, so I also run a small sensitivity test on new settings.

### 4. Identity and reproducibility

**Hash:** The hash covers canonical JSON with sorted keys, fixed separators and a schema version. Floats are normalized first, so `1` and `1.0` match. NaN and infinity are rejected.

**What the config hash does not cover:** The same config can give different weights under different code or data. A run is therefore identified by five things together: config hash, code commit, image digest, data manifest hash and starting checkpoint hash.

**Uncommitted code:** The launcher saves the patch with the record. For large or published runs it refuses uncommitted code.

**Randomness:** One root seed is stored. Each use gets its own seed from a stable hash of the root seed, a purpose name such as `data` or `dropout`, and the rank. Adding a new random step then does not shift the others.

| Level | Promise | Cost |
|---|---|---|
| 1. Same inputs | The identical record can be launched again. | almost none, and it is always on |
| 2. Same statistics | Metrics agree within the spread of several seeds. | extra seeds |
| 3. Same bits | Weights match on the same hardware and layout. | deterministic kernels, which can be slower and are missing for some operations |

**Resume:** A checkpoint must also hold optimizer state, random generator states, the step count and the position in the data. Fields marked `resume_ok`, such as the logging interval, may change on resume. A change to `d_model` is rejected. Any other change creates a new run with `parent_run_id` set, so the history stays honest.

### 5. Changing the schema

- **Add a field:** Give it a default that keeps the old behavior. Raise the schema version when the default changes meaning.
- **Rename a field:** Write a small migration function from version n to n + 1, and test it on stored configs. Reject a file that uses both names.
- **Change a default:** Treat it as a behavior change. Old records are safe, because the full resolved config includes every default value.
- **Old runs:** A rerun uses the old commit and image, so it needs no migration. A migration serves only comparison or a new run from an old config. It never rewrites the stored record.

**Hashes across versions:** I do not compare hashes from different schema versions. `cfg diff` migrates both configs in memory and compares fields.

### 6. Sweeps

A sweep file names a base config and a search space. The controller expands it into ordinary override lists, so each trial passes through the same `load`. It validates all trials before it submits the first one, and it caps the count. For example, five settings with ten values each make 100,000 trials, and the tool should refuse that by default. A random search stores its sampler seed and the final values of each trial.

### 7. Secrets, paths and cluster settings

- **Secrets:** A config holds only a reference such as `secret://team/key-name`. The worker fetches the value at run time. A check rejects strings that look like keys.
- **Paths:** Configs name data and checkpoints by a logical name and a content hash. The cluster maps that name to a local path.
- **Cluster settings:** Partition, priority and node type live in a separate section that is marked as not semantic. World size and batch layout can change numerical results, so they stay semantic.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Plain data files, not Python configs | They are safe to parse, easy to compare and simple to hash. | There are no loops or functions. | If users generate many similar files, I would let Python produce the data and still store the resolved result. |
| Dataclass schemas beside the code | The code and the schema change in one commit. | Other languages need an exported JSON Schema. | Several languages own configs together. |
| Several parents in `extends` | It supports small reusable pieces. | The order can surprise people. | If warnings are frequent, I would allow one parent plus named groups. |
| Strict unknown fields | Typing mistakes cannot pass. | Old files break after a field is removed. | I would keep it strict and supply migrations. |
| Store the resolved config, not only the sources | A record can be read without the old loader. | It uses more storage, about 215 GB per year. | I would not switch. |
| No interpolation such as `${a.b}` | Every value in a file is literal. | Derived values must be computed in code. | Only if a clear need appears. |

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| A shared base changes and shifts many experiments | CI prints the resolved difference | The owner approves, or the change goes to a new base file. |
| A file is edited while a job waits in the queue | The job compares its config hash with the record | The job uses the record, so the edit has no effect. |
| The registry is down at launch | Write errors and latency | The launch stops. Running jobs continue, because they already hold their config. |
| A launch request is retried | The idempotency key already exists | The registry returns the first run ID. |
| Ranks hold different configs | All ranks compare hashes at startup | The job stops before step one. |
| A field exists in the schema but no code reads it | A test build records which fields are read | CI warns the owner to delete or connect the field. |
| Data changes under a fixed name | Its content hash differs from the manifest | Preflight fails. |
| YAML reads a value in a surprising way | Type checks, for example when `no` becomes a boolean or a parser reads `3e-4` as text | The error names the file and the path. |

**Signals:** I watch launch rejections by rule, failures in the first ten minutes by cause, GPU hours lost to config errors, the share of runs with uncommitted code, and registry errors. Each week the system also relaunches a few small past runs and compares their metrics with the originals. This test checks reproducibility directly.

**Rollout:** I would first record resolved configs for existing jobs and change nothing else. Next I would show validation errors as warnings. After the false alarms are fixed, I would make them block launches, one team at a time.

**Follow-ups:**

1. **Two parents set the same field. Which wins?** The later parent wins, unless it is an ancestor of the earlier one. The tool warns about the conflict, and `cfg explain` shows each layer.
2. **What happens to AdamW settings after a switch to SGD?** Separate schemas per optimizer make the leftover field an error. The child uses `"$replace": true` to start from an empty section.
3. **How do you change the schema safely?** Every record has a schema version. Migrations are small tested functions, and stored records never change.
4. **Does the same config hash mean the same weights?** No. Code, data, image, starting checkpoint, hardware and nondeterministic kernels also matter.
5. **What may change on resume?** Only fields marked `resume_ok` may change. Other changes start a child run.
6. **Where do secrets go?** The config holds a reference, and the worker resolves it at run time.
7. **How do sweeps scale?** The controller expands them into ordinary override lists, validates them all first and applies a cap. The registry inserts trials in batches.
8. **Should configs contain Python?** I keep stored configs as data. Python may generate them, but the resolved output is what gets checked, reviewed and hashed.
9. **What can validation not catch?** It cannot catch a legal value that is a poor choice or that has no effect. Short trial runs and sensitivity tests cover part of that gap.

**What a strong answer shows at each level:** The source gives no level, so these bars are my own judgment.

- **Mid-level:** The candidate writes a working merge and typed build, rejects unknown fields, and stores the resolved config with the run.
- **Senior:** The candidate also handles shared ancestors, origins, complete error reports and the limits of a hash. They separate inputs, statistics and bits when they discuss reproducibility.
- **Staff:** The candidate also plans migrations, ownership of shared bases, protected settings and rollout to teams with old configs. They measure success by lost GPU hours and by past runs that can really be repeated.
