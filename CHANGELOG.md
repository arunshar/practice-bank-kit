# Changelog

This file records the notable changes to the project. Version numbers follow semantic versioning.

## 0.1.0 (unreleased)

### Added

- The `practicebank` command has the subcommands `init`, `new`, `blank`, `test`, `gates`, `index` and `review`.
- The blank generator keeps signatures and input types, and it removes function bodies, comments and helpers.
- The gates check the metadata, the solutions, the blanks and the planted-bug candidates.
- The review log plans spaced repetition from a local CSV file.
- The `practice-bank` skill and the plugin files support use from Claude Code.
- The first questions are in `bank/`.
