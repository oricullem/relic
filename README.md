# Relic

When working on evolving machine learning pipelines or shared codebases, keeping track of what changed, when, and why — without embedding metadata in your code — is a pain. Relic helps by managing per-file metadata in a way that naturally integrates with Git, making versioned recordkeeping simple and reliable.

**Relic** is a lightweight, Git-aware metadata registry manager for any non-ignored file in a Git repository. It tracks commit hashes and file-level content digests, allowing you to register and check versioned records in YAML format. This is especially useful for maintaining metadata for ML/DL model code (e.g., model/resnet.py), scripts, or internal modules that evolve alongside your codebase. Relic solves this by offering structured, versioned metadata management that integrates seamlessly with Git.


## ✨ Features

- 🧠 Git-integrated tracking — detects whether each file is registered, modified, or up-to-date
- 📝 Flat YAML format — each record corresponds to a registered file at a specific commit
- 🧩 Registry unit — multiple records can be grouped in a single YAML file to represent a shared logical component (e.g. a model or pipeline group)
- ⚙️ Configurable registry directories via `pyproject.toml`
- 💻 Simple CLI with `check` and `register` commands, usable in pre-commit hooks


## Record Schema

A typical record YAML looks like:

```yaml
records:
- arch_version: v0.1.0
  notes: "Initial version."
  timestamp: "2024-01-01T12:00:00"
  registered_name: "src/models/submodule.py"
  registered_commit: "12opqrs34"
  registered_file_hash: "abc123..."
  latest_name: "src/models/original_submodule.py"
  latest_available_commit: "k7s4e1k4i"
- ...
```

Saved at:

```
src/models/.module_registry/submodule.yaml
```


## ⚙️ Configuration via `pyproject.toml`

```toml
[tool.relic]
default_unit_subdir = ".local_units"
zones = ["src/models/", "configs/"]
```

- `default_unit_subdir`: base folder for saving registry units (default: `".local_units"`)
- `zones`: list of directories to scan for non-ignored files


## 🧪 Usage

Relic is currently experimental and under development. The CLI is usable and intended as the primary interface. A Python API is also available, but still in flux and subject to change.


### CLI

To use the CLI, install Relic with the `cli` extra:

```bash
poetry install --with cli
```

Once installed, you can use the following commands:

```bash
relic check
relic register
```

These commands validate or register versioned records based on Git status and your `pyproject.toml` configuration.

### 🧑‍💻 Python API (WIP)

Relic also offers a programmatic interface, which allows deeper integration within Python workflows. This API is still being finalized.

You can use it like this:

```python
from relic.config import get_default_unit_subdir, get_zone_dirs
from relic.registry import get_file_statuses, audit_and_update

# Load zone configuration
zone_dirs = get_zone_dirs()
unit_subdir = get_default_unit_subdir()

# Check file registry status
file_check_results = get_file_statuses(zone_dirs, unit_subdir)
print(file_check_results[0])  # e.g., FCR<reg?: True, status: renamed, zone: src/models, name: src/models/bert.py>

# Audit for outdated or unregistered files and optionally register them
audit_and_update(
    confirm_update_fn = lambda metadata_list: [False] * len(metadata_list),  # don't update, continue
    registerables_handler = lambda paths: False  # returning False means the handler succeeded and no abort is needed
    zone_dirs=zone_dirs,
    unit_subdir=unit_subdir
)
```

More API functions will be documented once the interface stabilizes.

### Pre-commit Hook

Relic can also be used in a pre-commit pipeline. To enable this, install `pre-commit` and add the following to your `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: relic-check
        name: relic check
        entry: relic check
        language: system
        types: [python]  # or adapt to your file types
```

Then install the hook with:

```bash
pre-commit install
```

Now Relic will automatically check registry status before each commit.


## 🔮 Potential Future Use

While Relic currently focuses on metadata consistency and module tracking, its structure is designed to support future extensions, including:

- 🧠 `save_model()` / `load_model()` using module-level metadata
- 🔄 Version history for individual modules
- 🧩 Multi-user collaborative registry workflows

## 🔍 How is Relic different from DVC?

At first glance, Relic may resemble a simplified case of DVC—it tracks files, stores metadata, and works alongside Git. But Relic is intentionally focused on a different problem space:

| Feature              | **Relic**                                                              | **DVC**                                                                |
|----------------------|-------------------------------------------------------------------------|------------------------------------------------------------------------|
| 📦 Primary Focus     | Per-file versioned metadata registration (e.g. source modules, configs)| Full ML pipeline management (data, model, parameters, outputs)         |
| 📁 File Scope        | Targets small, Git-tracked source files                                | Optimized for large data blobs and model artifacts                     |
| 📄 Format Simplicity | Flat YAML file per logical group of records                             | Declarative pipeline + lockfile with DAG semantics                     |
| 🧠 Metadata Semantics| Commit-based snapshot of each file’s state                             | Execution state tracking across pipeline steps                         |
| ⚙️ Complexity        | Minimal CLI: `check`, `register`                                       | Complex CLI: `repro`, `add`, `push`, `pull`, `params`, `metrics`, etc. |
| 🔗 Integration Style | Seamless Git + YAML layer                                              | Git + external cache + optional remote data storage                    |


Relic does **not** aim to replace DVC. Instead, it covers a specific but common need: tracking how source files (like models or scripts) evolve **semantically**, without committing blobs or setting up heavyweight infra.

This makes Relic especially suited for projects where:
- Files are already Git-tracked and small in size
- You want to track changes logically (e.g., different model versions, checkpoints)
- You need per-file registry metadata but don’t want full pipeline overhead

In short: Relic is the metadata layer you wish Git already had.


## 🛠 Development

```bash
poetry install --with dev,linters
pre-commit install
pre-commit run --all-files
```


## 📜 License

MIT
