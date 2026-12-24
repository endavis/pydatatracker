window.BENCHMARK_DATA = {
  "lastUpdate": 1798151025565,
  "repoUrl": "https://github.com/endavis/pydatatracker",
  "entries": {
    "Benchmark": [
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ad4ef64c0d00bfca8f892b32badafa0bc8f8170b",
          "message": "chore: migrate to pyproject-template (merges PR #9)\n\n* fix(observers): replace deprecated asyncio.iscoroutinefunction\n\n- Use `inspect.iscoroutinefunction` in `async_queue_observer`; the asyncio\n  alias emits a `DeprecationWarning` on Python 3.14 (slated for removal in\n  3.16), which failed both async-queue tests under `filterwarnings = error`.\n- Keep a reference to the task created for coroutine queues so it cannot be\n  garbage-collected before it runs (ruff RUF006).\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* refactor: add full type hints to library and tests\n\nPrepares the codebase for the strict ruff ANN rules and mypy configuration\nthat pyproject-template enforces. No runtime behavior or public API changes.\n\n- Annotate observers, tracked containers, decorators, `tracking_actor` and\n  `ChangeLogEntry` helpers; widen `_tracking_format_tree_location` to accept\n  `None`, which it already handled.\n- Fix the `TrackedAttr.__init__` docstring to document the real parameters\n  (`tracking_capture_snapshots`, `tracking_capture_stack`) instead of the\n  nonexistent `tracking_delimiter`.\n- Pass an explicit `encoding=\"utf-8\"` when reading observer config files.\n- Annotate test helpers and fixtures; no assertions changed.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* chore: migrate to pyproject-template\n\nAdopt https://github.com/endavis/pyproject-template (commit bed58ba) following\nits migration guide.\n\n- **Tooling**: doit tasks replace the justfile; template ruff, mypy, pytest,\n  coverage (70% gate), vulture, bandit, codespell, mutmut and commitizen config\n  in `pyproject.toml` replace `ruff.toml`; pre-commit, mkdocs, devcontainer and\n  AI-agent config added.\n- **Versioning**: hatch-vcs derives the version from git tags; `_version.py` is\n  now generated and untracked. Releases go through `doit release` /\n  `doit release_tag`.\n- **CI**: template workflows replace the old ci/release/testpypi workflows.\n- **Packaging**: no runtime dependencies (template's `click`/`rich` dropped;\n  `rich` moved to the dev extra for the tooling); skeleton console script\n  removed; `py.typed` added; `pydatatracker.types` made a regular package so\n  mkdocstrings can resolve it.\n- **Tests**: template tooling tests added; skeleton tests removed; benchmarks\n  rewritten against TrackedDict/TrackedList; mutmut selection points at the\n  project tests.\n- **Docs**: architecture and debugging notes moved into the template layout\n  with frontmatter; obsolete `docs/packaging.md` removed; README, index, usage\n  and API reference rewritten for pydatatracker; project overview and\n  observability conventions kept in AGENTS.md.\n- **Template workarounds**: `tools/pyproject_template/configure.py` restored\n  (the package `__init__` imports it after it self-deletes); skeleton paths\n  and substituted worked-example paths listed in\n  `.config/pyproject_template/sync-exclude.toml`.\n\nCloses #8\nFixes #7\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* fix(changelog): make entry timestamps strictly increasing\n\n`ChangeLogEntry.created_time` came straight from `datetime.now()`. On Windows\nconsecutive entries can share a clock reading, so `changes_since(entry)` also\nreturned earlier entries with the same timestamp (the `init` entry, in the\nWindows CI failure of `test_last_change_and_changes_since`), and sorting by\ntime had ties.\n\n- Add `_next_timestamp()`, which bumps a tied or earlier reading by one\n  microsecond under a lock so every entry's timestamp is unique and ordered.\n- Add a regression test that freezes the clock; it fails without the fix on\n  any platform.\n\nRefs #8\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* test(exporters): assert the exact HTTP exporter URL\n\n`startswith(\"https://api.example.com\")` was flagged by CodeQL as incomplete URL\nsubstring sanitization. `HttpExporter` passes its URL through unchanged, so\ncompare for equality, which is also the stricter check.\n\nRefs #8\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* test: assert __version__ matches installed metadata\n\n- Add `tests/test_version.py`, which fails if `pydatatracker.__version__`\n  drifts from `importlib.metadata.version(\"pydatatracker\")`, as it did when\n  `_version.py` was hardcoded to 0.2.0 while 0.1.0 was published (#7). Listed\n  in the mutmut test selection because it imports the package.\n- CHANGELOG: the entries filed under an unreleased \"0.2.0\" shipped in the\n  0.1.0 PyPI release (2025-12-04), so file them there, and record this PR's\n  changes under Unreleased.\n\nRefs #8\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* test: replace wall-clock snapshot timing test with a deterministic check\n\n`test_snapshot_mode_relative_timing` asserted that 2000 assignments with\nsnapshots on took at least as long as with them off. Under the CI coverage job\n(ubuntu, newest Python) both modes take ~1.75s and runner noise decided the\norder, so it failed intermittently.\n\n- Remove the timing assertion. The off-vs-on cost is measured by\n  `test_bench_trackeddict_default` / `test_bench_trackeddict_snapshots` in\n  `tests/benchmarks/`, which do not gate CI.\n- Add `test_tracked_list_snapshot_opt_in_records_repr`, mirroring the existing\n  TrackedDict test, so snapshot behavior is asserted for both containers.\n\nRefs #8\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T18:57:06Z",
          "tree_id": "5efbf3ac97690377a66318e57b862ae67afefca8",
          "url": "https://github.com/endavis/pydatatracker/commit/ad4ef64c0d00bfca8f892b32badafa0bc8f8170b"
        },
        "date": 1793645881145,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 261.0811121961923,
            "unit": "iter/sec",
            "range": "stddev: 0.00006116886115184545",
            "extra": "mean: 3.8302272867925393 msec\nrounds: 265"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 114.34957226921166,
            "unit": "iter/sec",
            "range": "stddev: 0.00012802644136501327",
            "extra": "mean: 8.745113603448498 msec\nrounds: 116"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 259.5132273516499,
            "unit": "iter/sec",
            "range": "stddev: 0.00009348799676721513",
            "extra": "mean: 3.8533681315787556 msec\nrounds: 266"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 265.2199712241484,
            "unit": "iter/sec",
            "range": "stddev: 0.00006693578362849439",
            "extra": "mean: 3.770455125925862 msec\nrounds: 270"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "72c335479734af60df2999d635713dc01d660f9a",
          "message": "chore: record template sync point and keep CHANGELOG hand-written (merges PR #13, addresses #12)\n\n- Record template commit `bed58ba` (the commit the migration copied) as the\n  sync point in `.config/pyproject_template/settings.toml`, via a\n  `manage.py check` pinned to that commit followed by `manage.py sync`.\n  `manage.py check` now has a baseline, and `template-sync` can review the\n  template commits since it. `sync` rewrites the file with only `[template]`;\n  the dropped `[project]` values are also in `pyproject.toml`, which the\n  management scripts fall back to.\n- Set `[tool.commitizen].update_changelog_on_bump = false`. A simulated\n  `cz bump --changelog` deleted the hand-written `[Unreleased]` section and\n  appended generated sections, including a duplicate `v0.1.0`. With the key\n  false, `doit release` renames `[Unreleased]` to the release version and\n  keeps every existing entry.\n\nRefs #12\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T19:16:53Z",
          "tree_id": "bc1de5c0018c916e230e42811915802aa33f5df2",
          "url": "https://github.com/endavis/pydatatracker/commit/72c335479734af60df2999d635713dc01d660f9a"
        },
        "date": 1793647058453,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 257.41054451562894,
            "unit": "iter/sec",
            "range": "stddev: 0.00006353001647790563",
            "extra": "mean: 3.884844740458113 msec\nrounds: 262"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 111.17490036495265,
            "unit": "iter/sec",
            "range": "stddev: 0.00028233370572503495",
            "extra": "mean: 8.994836035088053 msec\nrounds: 114"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 258.794645645831,
            "unit": "iter/sec",
            "range": "stddev: 0.00008591291448478952",
            "extra": "mean: 3.8640675795454165 msec\nrounds: 264"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 266.5937521564434,
            "unit": "iter/sec",
            "range": "stddev: 0.00006490234061766139",
            "extra": "mean: 3.751025640740361 msec\nrounds: 270"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "909b3bdd7d660edfba89f95dbf639b3bea0500ce",
          "message": "docs: replace placeholder contact email in SECURITY.md and CODE_OF_CONDUCT.md (merges PR #15, addresses #14)\n\nThe configurator filled both contact addresses from the maintainer email,\nwhich was unset, so they kept the template placeholder\n`your.email@example.com`. Use `endavis.github@endavis.net`.\n\nRefs #14\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T19:22:06Z",
          "tree_id": "c77f4f545018b8adcc68456cc3d501900a5571ac",
          "url": "https://github.com/endavis/pydatatracker/commit/909b3bdd7d660edfba89f95dbf639b3bea0500ce"
        },
        "date": 1793647372954,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 461.48410112584907,
            "unit": "iter/sec",
            "range": "stddev: 0.00030475256385545694",
            "extra": "mean: 2.166921888663928 msec\nrounds: 494"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 212.237432589946,
            "unit": "iter/sec",
            "range": "stddev: 0.00041142090507310377",
            "extra": "mean: 4.711704188073425 msec\nrounds: 218"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 489.9799046188481,
            "unit": "iter/sec",
            "range": "stddev: 0.000026107490297648245",
            "extra": "mean: 2.0409000258447185 msec\nrounds: 503"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 493.56698260156105,
            "unit": "iter/sec",
            "range": "stddev: 0.0000387068494922279",
            "extra": "mean: 2.0260674543687296 msec\nrounds: 515"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9cb5ca5a0a3492af11de5c74cc12c038e5ec35d9",
          "message": "chore: synchronize with pyproject-template f85f7a6 (merges PR #18, addresses #17)\n\nSyncs the following template improvements (bed58ba...f85f7a6):\n- endavis/pyproject-template#1181 (configure.py no longer deletes itself\n  while `__init__` and manage.py still import it)\n- endavis/pyproject-template#1182 (doc-path test exempts worked-example\n  modules in any package name via `ALLOWED_PATTERNS`)\n- endavis/pyproject-template#1183 (configurator prints the migration guide's\n  step 6 cleanup during a migration)\n- endavis/pyproject-template#1185 (factory_boy example uses `username`\n  instead of the substituted `__GH_OWNER__`)\n- endavis/pyproject-template#1187 (.gitignore covers SQLite's `.doit.db-wal`\n  and `.doit.db-shm`)\n- endavis/pyproject-template#1189 (major_version_zero release tests no longer\n  read the project's real CHANGELOG.md)\n\nLocal follow-ups from the approved plan:\n- Drop the `cache`/`provider`/`farewell` entries from `sync-exclude.toml`;\n  `ALLOWED_PATTERNS` now covers them.\n- Record `f85f7a6` as the sync point.\n\nSkipped: the template repository's own README.md change, README.template.md,\nthe template-owned configure tests (ADR-9017), and examples/api/tests.\n\nRefs #17\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T20:38:10Z",
          "tree_id": "b6cb20fdadd8646952ef7e0145bb0feab4790cec",
          "url": "https://github.com/endavis/pydatatracker/commit/9cb5ca5a0a3492af11de5c74cc12c038e5ec35d9"
        },
        "date": 1793651941714,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 264.1292338558882,
            "unit": "iter/sec",
            "range": "stddev: 0.0000571141651192138",
            "extra": "mean: 3.786025444444408 msec\nrounds: 270"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 113.74055056007623,
            "unit": "iter/sec",
            "range": "stddev: 0.0001646929131120955",
            "extra": "mean: 8.791939155172399 msec\nrounds: 116"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 259.1938374259751,
            "unit": "iter/sec",
            "range": "stddev: 0.0004142690088558363",
            "extra": "mean: 3.8581164194754307 msec\nrounds: 267"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 268.732708139165,
            "unit": "iter/sec",
            "range": "stddev: 0.00004514427737385995",
            "extra": "mean: 3.721169659340996 msec\nrounds: 273"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "50189fa45021fc76c2cf94e008d82489cefa1a0a",
          "message": "release: v0.1.1 (merges PR #16)\n\nchore: update changelog for v0.1.1",
          "timestamp": "2026-11-02T20:50:41Z",
          "tree_id": "287082985f10a98ced53f30506cc70cb0cc4ff15",
          "url": "https://github.com/endavis/pydatatracker/commit/50189fa45021fc76c2cf94e008d82489cefa1a0a"
        },
        "date": 1793652714283,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 258.2050563082543,
            "unit": "iter/sec",
            "range": "stddev: 0.000052808912817773456",
            "extra": "mean: 3.872890850000105 msec\nrounds: 260"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 109.10329953433565,
            "unit": "iter/sec",
            "range": "stddev: 0.0008855308510217438",
            "extra": "mean: 9.165625643478291 msec\nrounds: 115"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 254.57408449144742,
            "unit": "iter/sec",
            "range": "stddev: 0.00020790583509294476",
            "extra": "mean: 3.928129613026638 msec\nrounds: 261"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 257.63159887191034,
            "unit": "iter/sec",
            "range": "stddev: 0.0004380664611714954",
            "extra": "mean: 3.8815114464945015 msec\nrounds: 271"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "74abed7b36030a27c19c15b15da35406d8cb7fd8",
          "message": "release: v0.1.2 (merges PR #19)\n\nchore: update changelog for v0.1.2",
          "timestamp": "2026-11-02T21:24:33Z",
          "tree_id": "78c341f6a7b9e01e25bc5e35e051745f64f80046",
          "url": "https://github.com/endavis/pydatatracker/commit/74abed7b36030a27c19c15b15da35406d8cb7fd8"
        },
        "date": 1793654837367,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 311.04094688498105,
            "unit": "iter/sec",
            "range": "stddev: 0.00010492656041083084",
            "extra": "mean: 3.2150107888199915 msec\nrounds: 322"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 143.963033724553,
            "unit": "iter/sec",
            "range": "stddev: 0.0001056972766159029",
            "extra": "mean: 6.946227612244666 msec\nrounds: 147"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 312.1318864236718,
            "unit": "iter/sec",
            "range": "stddev: 0.0000674243039380227",
            "extra": "mean: 3.203773928571499 msec\nrounds: 322"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 316.2696124189835,
            "unit": "iter/sec",
            "range": "stddev: 0.00006076016466307872",
            "extra": "mean: 3.1618592515149166 msec\nrounds: 330"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7c27f70ccf0c9438f72f3b5e6671b15339c9112b",
          "message": "fix: register parent-child observer link weakly to break reference cycle (merges PR #20, addresses #4)\n\nThe parent registered its bound _tracking_notify_observers on each tracked\nchild, so parent and child kept each other alive until the cyclic GC ran.\nThe child now holds that link through weakref.WeakMethod.\n\ntracking_add_observer gains weak=False. External observers stay strongly\nheld by default; weak=True stores WeakMethod/weakref.ref (strong fallback\nfor non-weakrefable callables), and dead references are dropped silently\nduring notification. Priority order, de-duplication and removal by\nequality are unchanged.\n\nAddresses #4\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T21:45:54Z",
          "tree_id": "a656c9a722995236d3dc52a20de06fcb38105677",
          "url": "https://github.com/endavis/pydatatracker/commit/7c27f70ccf0c9438f72f3b5e6671b15339c9112b"
        },
        "date": 1793656157752,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 413.25969045649555,
            "unit": "iter/sec",
            "range": "stddev: 0.00010919847536145721",
            "extra": "mean: 2.4197859677419262 msec\nrounds: 434"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 178.66001864454162,
            "unit": "iter/sec",
            "range": "stddev: 0.000734862477803635",
            "extra": "mean: 5.597223192893424 msec\nrounds: 197"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 420.77305742723536,
            "unit": "iter/sec",
            "range": "stddev: 0.000036660595117702654",
            "extra": "mean: 2.3765780207372966 msec\nrounds: 434"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 418.83176010474403,
            "unit": "iter/sec",
            "range": "stddev: 0.00003586343996740911",
            "extra": "mean: 2.387593528604215 msec\nrounds: 437"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2af279c93198b07c547d2262c95f61be89aa7e00",
          "message": "fix: check recorded changes by UUID set instead of scanning the log (merges PR #21, addresses #1)\n\n_tracking_notify_observers in TrackedDict, TrackedList and TrackedAttr\nchecked `entry not in self._tracking_changes`, a linear scan calling\nChangeLogEntry.__eq__ (which compares uuid) on every recorded change, so\neach change cost grew with history length.\n\nTrackBase now keeps a _tracking_change_uuids set next to the list, and\nevery append goes through _tracking_record_change, so the two cannot\ndiverge. Membership semantics are unchanged.\n\nAddresses #1\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T22:11:59Z",
          "tree_id": "fbe78e89318dc862bdc8728725a5ffdd7fcaeb00",
          "url": "https://github.com/endavis/pydatatracker/commit/2af279c93198b07c547d2262c95f61be89aa7e00"
        },
        "date": 1793657569547,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 568.2827687042142,
            "unit": "iter/sec",
            "range": "stddev: 0.000024850188971569744",
            "extra": "mean: 1.7596873512110494 msec\nrounds: 578"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 184.6528119573044,
            "unit": "iter/sec",
            "range": "stddev: 0.00004361923859109433",
            "extra": "mean: 5.415568760638322 msec\nrounds: 188"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 565.8530349197381,
            "unit": "iter/sec",
            "range": "stddev: 0.00004190604251136311",
            "extra": "mean: 1.7672433269565169 msec\nrounds: 575"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 588.4169623376337,
            "unit": "iter/sec",
            "range": "stddev: 0.00002673112074627372",
            "extra": "mean: 1.6994751409395976 msec\nrounds: 596"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 109999.30333390605,
            "unit": "iter/sec",
            "range": "stddev: 3.4366989784811525e-7",
            "extra": "mean: 9.090966666983984 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 62707.32609647719,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030374993501751805",
            "extra": "mean: 15.947100000109533 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 27209.452926401682,
            "unit": "iter/sec",
            "range": "stddev: 0.000008189466523350715",
            "extra": "mean: 36.751933333789566 usec\nrounds: 30"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c318a6e11b032acd9c311aaecfb950226ba212ce",
          "message": "feat: declare monitored fields on the class and make the init entry optional (merges PR #25, addresses #5)\n\nTrackedAttr subclasses can declare `_tracking_fields`. Declared fields are\nmonitored from their first assignment, which records no change entry; later\nassignments record `update` as before. Fields are merged across the MRO,\nparent first. `tracking_add_attribute_to_monitor` is unchanged for dynamic\nfields.\n\nTrackBase, TrackedDict, TrackedList and TrackedAttr accept\n`tracking_record_init`. It resolves from the explicit kwarg, then the\nparent, then the class default: existing classes still record `init`;\nclasses that declare fields default to off.\n\nTrackedAttr.__setattr__ now sends `_tracking_*` internals and unmonitored,\nundeclared names straight to object.__setattr__.\n\nCreating an object with 4 declared fields is about 3.6x faster than the\nprevious monitored-field path, with 0 history entries.\n\nAddresses #5\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-02T22:30:12Z",
          "tree_id": "5b1893bf71a2f182d6806b18c7e8a25ea1dd601f",
          "url": "https://github.com/endavis/pydatatracker/commit/c318a6e11b032acd9c311aaecfb950226ba212ce"
        },
        "date": 1793658697634,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 425.199378713226,
            "unit": "iter/sec",
            "range": "stddev: 0.000254959100816802",
            "extra": "mean: 2.3518378672760147 msec\nrounds: 437"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 137.10907422804087,
            "unit": "iter/sec",
            "range": "stddev: 0.00008709281292598185",
            "extra": "mean: 7.293463292858299 msec\nrounds: 140"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 424.9535224748849,
            "unit": "iter/sec",
            "range": "stddev: 0.00004068607132774486",
            "extra": "mean: 2.3531985196312872 msec\nrounds: 433"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 438.9480977709991,
            "unit": "iter/sec",
            "range": "stddev: 0.00007712982787393196",
            "extra": "mean: 2.278173672646154 msec\nrounds: 446"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 67838.6164381418,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011901228764625778",
            "extra": "mean: 14.740866670119127 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 55315.64953016108,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011651731208093736",
            "extra": "mean: 18.078066668181236 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 30278.623896988705,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035204363416794477",
            "extra": "mean: 33.02660000012262 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 49504.03233838799,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024439989097707843",
            "extra": "mean: 20.200374651592742 usec\nrounds: 51664"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1847063.1728468863,
            "unit": "iter/sec",
            "range": "stddev: 6.713602900425368e-8",
            "extra": "mean: 541.3999990366847 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 81234.78936429568,
            "unit": "iter/sec",
            "range": "stddev: 0.000001856449672553875",
            "extra": "mean: 12.309996835413967 usec\nrounds: 83739"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c88a0cc96229dff4fbc163f179ddc4e0c3a77abd",
          "message": "docs: fix tracking actors example to read the actor change, not init (merges PR #28, addresses #27)\n\nThe example indexed tracking_changes()[0], the init entry, which has an\nempty actor. Use [-1], the change recorded under tracking_actor.\n\nAddresses #27\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T10:34:58Z",
          "tree_id": "69335f6d924f1528339632707354ef4bd2303ba7",
          "url": "https://github.com/endavis/pydatatracker/commit/c88a0cc96229dff4fbc163f179ddc4e0c3a77abd"
        },
        "date": 1793702155520,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 401.4214668169467,
            "unit": "iter/sec",
            "range": "stddev: 0.00021350389368682455",
            "extra": "mean: 2.491147291970842 msec\nrounds: 411"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 135.5054262341809,
            "unit": "iter/sec",
            "range": "stddev: 0.0001537918858550771",
            "extra": "mean: 7.379778270073088 msec\nrounds: 137"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 415.4416879281106,
            "unit": "iter/sec",
            "range": "stddev: 0.00003624945062105394",
            "extra": "mean: 2.4070766826198806 msec\nrounds: 397"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 430.7969247887397,
            "unit": "iter/sec",
            "range": "stddev: 0.000038587572915270294",
            "extra": "mean: 2.32127933710389 msec\nrounds: 442"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 68716.08574368234,
            "unit": "iter/sec",
            "range": "stddev: 5.57969810446791e-7",
            "extra": "mean: 14.55263333435634 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 55148.98497862346,
            "unit": "iter/sec",
            "range": "stddev: 9.002375228350109e-7",
            "extra": "mean: 18.132700001416424 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 29402.45392884039,
            "unit": "iter/sec",
            "range": "stddev: 0.000010143726359707397",
            "extra": "mean: 34.010766666625614 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 49320.625418789095,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028921707326768112",
            "extra": "mean: 20.275493092572216 usec\nrounds: 51611"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1801915.4371494048,
            "unit": "iter/sec",
            "range": "stddev: 6.910194750704123e-8",
            "extra": "mean: 554.9649996794415 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 80635.04444440364,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015339609663013317",
            "extra": "mean: 12.401555761397036 usec\nrounds: 83669"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2010d02afa2c11c0a5dd1448385c5be1a9a0b8f3",
          "message": "fix: skip stack and actor capture in ChangeLogEntry.copy (merges PR #29, addresses #26)\n\nfix: skip stack and actor capture in ChangeLogEntry.copy (addresses #26)\n\ncopy() built the new entry with the default capture_stack=True, ran\nget_stack() and find_relevant_actor(), then overwrote both with the\noriginal's values. Construct it with capture_stack=False instead.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T10:40:23Z",
          "tree_id": "fe22f68fb4a1041976f1506b830a7f8046f9c4de",
          "url": "https://github.com/endavis/pydatatracker/commit/2010d02afa2c11c0a5dd1448385c5be1a9a0b8f3"
        },
        "date": 1793702483096,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 560.5441070275258,
            "unit": "iter/sec",
            "range": "stddev: 0.00012916493142256635",
            "extra": "mean: 1.7839809347079525 msec\nrounds: 582"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 186.22095577519886,
            "unit": "iter/sec",
            "range": "stddev: 0.00003464010128923777",
            "extra": "mean: 5.369964920635325 msec\nrounds: 189"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 570.7586537732108,
            "unit": "iter/sec",
            "range": "stddev: 0.00003160934755446947",
            "extra": "mean: 1.7520540308747503 msec\nrounds: 583"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 583.3794087317405,
            "unit": "iter/sec",
            "range": "stddev: 0.000043380434568014055",
            "extra": "mean: 1.7141503197275807 msec\nrounds: 588"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 107025.51131008548,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014538428433803657",
            "extra": "mean: 9.343566667041614 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 70555.36479912722,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014158360766296532",
            "extra": "mean: 14.173266665788256 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32226.565646478637,
            "unit": "iter/sec",
            "range": "stddev: 0.0000058283122009534685",
            "extra": "mean: 31.0303000006229 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 67198.17719607019,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013177617347328849",
            "extra": "mean: 14.881356038605182 usec\nrounds: 69147"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 2628431.736490131,
            "unit": "iter/sec",
            "range": "stddev: 4.9425320085384875e-8",
            "extra": "mean: 380.45500140526656 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 109042.32766237827,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010305758244549855",
            "extra": "mean: 9.170750674877784 usec\nrounds: 113727"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d7f5a924c94ae820d93f31b77f0085e94b796e3a",
          "message": "fix: link children assigned into an empty tracked container (merges PR #33, addresses #22)\n\nTrackBase.__init__ tested `if tracking_parent:`. An empty TrackedDict or\nTrackedList parent is falsy, so a child assigned via __setitem__, update,\nsetdefault, append, insert or extend was converted but never linked: its\nchanges did not reach the parent, and it did not inherit the parent's\nsnapshot, stack or record-init settings. Both checks now use\n`is not None`.\n\nLinking more children exposed unlink leaks, fixed here too:\n- TrackedDict.__setitem__ now reports an overwritten child as removed\n- TrackedDict.__delitem__ and TrackedList.__setitem__ no longer skip an\n  empty old child (truthiness check)\n- TrackedList.remove unlinks the stored object, including at index 0\n- re-assigning the same object (setitem/update) keeps the child linked\n\ntest_tracked_dict_child_updates_do_not_touch_parent_log asserted the\nunlinked behaviour; it is rewritten as\ntest_tracked_dict_setitem_child_updates_forward_to_parent, with the\nrepo admin's approval.\n\nAddresses #22\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T10:51:56Z",
          "tree_id": "d47a0cba5fa81b06466316040dd687d355655098",
          "url": "https://github.com/endavis/pydatatracker/commit/d7f5a924c94ae820d93f31b77f0085e94b796e3a"
        },
        "date": 1793703164441,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 633.266037966941,
            "unit": "iter/sec",
            "range": "stddev: 0.000013561874721288413",
            "extra": "mean: 1.5791151586313301 msec\nrounds: 643"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 220.78722363781608,
            "unit": "iter/sec",
            "range": "stddev: 0.0000261966634811898",
            "extra": "mean: 4.52924758744383 msec\nrounds: 223"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 630.4629019394056,
            "unit": "iter/sec",
            "range": "stddev: 0.000013421558880486204",
            "extra": "mean: 1.586136150000006 msec\nrounds: 640"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 627.1089871512322,
            "unit": "iter/sec",
            "range": "stddev: 0.00003457594512505327",
            "extra": "mean: 1.5946191499227267 msec\nrounds: 647"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 110748.92110976079,
            "unit": "iter/sec",
            "range": "stddev: 4.316218562861631e-7",
            "extra": "mean: 9.0294333342437 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 69177.98111107439,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016395941409922577",
            "extra": "mean: 14.455466666400223 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 28013.637038722096,
            "unit": "iter/sec",
            "range": "stddev: 0.0000065931794090146486",
            "extra": "mean: 35.69689999973018 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 76579.19222153322,
            "unit": "iter/sec",
            "range": "stddev: 0.000001340996701363604",
            "extra": "mean: 13.058377491200687 usec\nrounds: 85602"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 2852212.602471992,
            "unit": "iter/sec",
            "range": "stddev: 6.230568976943861e-8",
            "extra": "mean: 350.60500017891627 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 131742.2428183742,
            "unit": "iter/sec",
            "range": "stddev: 8.705403289166725e-7",
            "extra": "mean: 7.590579745774066 usec\nrounds: 142390"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a9202457ba457708788da9309cacdd88668647e6",
          "message": "fix: set a declared field before monitoring it (merges PR #34, addresses #32)\n\nTrackedAttr._tracking_start_declared_field appended the name to\n_tracking_attributes_to_monitor before converting and setting the value.\nConverting a non-empty dict or list links the child, which forwards its\nconstruction entries; TrackedAttr._tracking_notify_observers then called\ngetattr on the not-yet-set attribute and raised AttributeError. The value\nis now converted and set first, then monitored. The first assignment still\nrecords no entry for the field itself.\n\nAddresses #32\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T11:00:10Z",
          "tree_id": "aec20b969b2e41460e2136dca3bc3df33f5e6e59",
          "url": "https://github.com/endavis/pydatatracker/commit/a9202457ba457708788da9309cacdd88668647e6"
        },
        "date": 1793703667456,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 433.17757231545494,
            "unit": "iter/sec",
            "range": "stddev: 0.00003852105713753218",
            "extra": "mean: 2.3085221025057256 msec\nrounds: 439"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 139.23936198879724,
            "unit": "iter/sec",
            "range": "stddev: 0.00004854698559891519",
            "extra": "mean: 7.181877205674476 msec\nrounds: 141"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 428.6355388006479,
            "unit": "iter/sec",
            "range": "stddev: 0.00004134219039665977",
            "extra": "mean: 2.332984340957984 msec\nrounds: 437"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 444.5867854468523,
            "unit": "iter/sec",
            "range": "stddev: 0.00009226244507583786",
            "extra": "mean: 2.2492796293864297 msec\nrounds: 456"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 65148.27748936302,
            "unit": "iter/sec",
            "range": "stddev: 0.00000501666372622295",
            "extra": "mean: 15.349599997686408 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 50762.96741418709,
            "unit": "iter/sec",
            "range": "stddev: 0.000005273278902187715",
            "extra": "mean: 19.699399994503136 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31270.03235748391,
            "unit": "iter/sec",
            "range": "stddev: 0.000007942566563453402",
            "extra": "mean: 31.9795000071584 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 48705.513502876405,
            "unit": "iter/sec",
            "range": "stddev: 0.000002943584210810424",
            "extra": "mean: 20.531556451836664 usec\nrounds: 51451"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1841061.1862842718,
            "unit": "iter/sec",
            "range": "stddev: 7.193057753979442e-8",
            "extra": "mean: 543.1650004084076 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 79895.16029126328,
            "unit": "iter/sec",
            "range": "stddev: 0.000001654093474420399",
            "extra": "mean: 12.516402700168964 usec\nrounds: 84589"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "26d340140d6af85efb8c5a20c448574a96a8c914",
          "message": "feat: record only init when building a tracked container (merges PR #35, addresses #24)\n\nBuilding a TrackedDict or TrackedList with contents recorded an update\nentry per initial item, because _tracking_convert_all_values re-assigned\neach item through the tracked __setitem__. That happened with or without\ntracking_auto_convert. Construction now converts items through the plain\ndict/list __setitem__ and records only init.\n\nA child is linked to its parent after it has recorded its own init and\nconverted its values, so its construction entries are no longer forwarded:\nassigning a container into a parent adds one parent entry (the add/update\nfor the assignment). _tracking_add_child_tracked_item now locks or unlocks\nthe child only when its state differs from the parent's, so new children\nno longer log a redundant unlock.\n\nLater mutations of nested children are still forwarded, and lock() still\npropagates to every descendant.\n\nBREAKING CHANGE: default change-log contents differ. Construction no\nlonger records per-item update entries; a parent no longer receives a\nchild's construction entries (init, per-item update) when the child is\nassigned; child logs no longer start with unlock. Code that counted or\nfiltered these entries, or used the forwarded child init as a creation\nrecord, should use the parent's add/update entry for the assignment,\nwhose value holds a repr of the assigned container.\n\nAddresses #24\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T11:21:57Z",
          "tree_id": "dca4f3aca8a7f1f2a485b412fac6071e107449aa",
          "url": "https://github.com/endavis/pydatatracker/commit/26d340140d6af85efb8c5a20c448574a96a8c914"
        },
        "date": 1793704974265,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 548.6199853036082,
            "unit": "iter/sec",
            "range": "stddev: 0.0001583670102915349",
            "extra": "mean: 1.8227553257043607 msec\nrounds: 568"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 181.6468484839124,
            "unit": "iter/sec",
            "range": "stddev: 0.00033905595296753073",
            "extra": "mean: 5.50518772192497 msec\nrounds: 187"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 568.5670806282485,
            "unit": "iter/sec",
            "range": "stddev: 0.000024243156150238385",
            "extra": "mean: 1.7588074196892156 msec\nrounds: 579"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 579.3909145853781,
            "unit": "iter/sec",
            "range": "stddev: 0.000026547074172224357",
            "extra": "mean: 1.725950433164139 msec\nrounds: 591"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 108506.1595231119,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013769823562163888",
            "extra": "mean: 9.216066667505629 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 65270.4590272038,
            "unit": "iter/sec",
            "range": "stddev: 0.0000048897554675505414",
            "extra": "mean: 15.320866666238922 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 25399.90026304247,
            "unit": "iter/sec",
            "range": "stddev: 0.0000073994927949731985",
            "extra": "mean: 39.370233333357874 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 67816.24856500482,
            "unit": "iter/sec",
            "range": "stddev: 0.000001402908412267019",
            "extra": "mean: 14.745728658839875 usec\nrounds: 70767"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 2689726.5912551354,
            "unit": "iter/sec",
            "range": "stddev: 3.831630856788041e-8",
            "extra": "mean: 371.78499972867485 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 110637.55874703832,
            "unit": "iter/sec",
            "range": "stddev: 8.813793657705475e-7",
            "extra": "mean: 9.03852192080991 usec\nrounds: 114640"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0e1cc010a0a0c45d73f2e1e68eb7ce335cc68bd5",
          "message": "feat: add tracking_max_changes to cap change history (merges PR #36, addresses #2)\n\nTrackBase, TrackedDict, TrackedList and TrackedAttr accept\ntracking_max_changes: int | None. It resolves from the explicit kwarg,\nthen tracking_parent, then None, so children inherit a parent's cap\nunless they pass their own.\n\nWith a cap, history is a deque(maxlen=cap) and the oldest entries are\ndropped first; _tracking_record_change discards the evicted entry's uuid\nso the dedup set stays in sync. A cap of 0 keeps no history while\nobservers still fire; a negative cap raises ValueError. With the default\nNone, history stays a list and behaves as before.\n\ntracking_changes() and tracking_get_formatted_updates() use islice\ninstead of slicing, so return types are unchanged for capped objects.\n\nAddresses #2\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T11:29:33Z",
          "tree_id": "6b4c7ccbe889d54bbb81e56e2d87b63e5685fcff",
          "url": "https://github.com/endavis/pydatatracker/commit/0e1cc010a0a0c45d73f2e1e68eb7ce335cc68bd5"
        },
        "date": 1793705426487,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 740.0220314233916,
            "unit": "iter/sec",
            "range": "stddev: 0.00035471364064023036",
            "extra": "mean: 1.3513111198548442 msec\nrounds: 826"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 254.75157307035747,
            "unit": "iter/sec",
            "range": "stddev: 0.0002088249251702279",
            "extra": "mean: 3.9253928364313544 msec\nrounds: 269"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 777.4969842454881,
            "unit": "iter/sec",
            "range": "stddev: 0.00004466623707613746",
            "extra": "mean: 1.2861786222494962 msec\nrounds: 818"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 831.2443246805376,
            "unit": "iter/sec",
            "range": "stddev: 0.000025738177159819966",
            "extra": "mean: 1.203015732329142 msec\nrounds: 863"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 837.9668565628386,
            "unit": "iter/sec",
            "range": "stddev: 0.000023240683728959413",
            "extra": "mean: 1.1933646207700705 msec\nrounds: 857"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 158316.35830398352,
            "unit": "iter/sec",
            "range": "stddev: 4.002184517969774e-7",
            "extra": "mean: 6.3164666665708555 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 97297.4024838204,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023816640324324217",
            "extra": "mean: 10.277766666651662 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 40219.54509057999,
            "unit": "iter/sec",
            "range": "stddev: 0.00000945111938459512",
            "extra": "mean: 24.86353333305639 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 91258.85821018757,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011480614125532242",
            "extra": "mean: 10.957840363253267 usec\nrounds: 93932"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 3363775.498062499,
            "unit": "iter/sec",
            "range": "stddev: 5.851395702759098e-8",
            "extra": "mean: 297.2850003146732 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 147624.31406380242,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010215976696560173",
            "extra": "mean: 6.773951881448238 usec\nrounds: 153870"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b15243d6ff9a3f88f9fe825672a98c7eb964f58e",
          "message": "fix: track in-place operators and slices on tracked containers (merges PR #40, addresses #3)\n\nTrackedList inherited list.__iadd__ and list.__imul__, so += and *=\nmutated without recording a change or checking the lock. Slice indexes\nraised TypeError in __setitem__ and __delitem__, and TrackedDict |=\nraised NotImplementedError.\n\n- TrackedList.__iadd__ delegates to extend and returns self, so += is\n  tracked, honours the lock, and converts and links new items (#30)\n- TrackedList.__imul__ is tracked: n >= 1 records an add at the new\n  indexes; n <= 0 clears the list and unlinks children\n- __setitem__ and __delitem__ accept slices, with location repr(slice).\n  A wrong-size extended-slice assignment raises ValueError before\n  anything is converted, linked or recorded. Replaced children are\n  unlinked; re-assigning the same object keeps the link\n- TrackedDict.__ior__ delegates to update and returns self\n\nAlso fixes TrackedList.extend recording the wrong location for any\ncount other than two items (adding [4] to [1, 2, 3] recorded \"2\", and\nextending an empty list recorded \"-1\"), which += now goes through.\n\nAddresses #3\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T11:57:06Z",
          "tree_id": "4a3dd5374ee91d07e73d1d6d70f801d2c4701f13",
          "url": "https://github.com/endavis/pydatatracker/commit/b15243d6ff9a3f88f9fe825672a98c7eb964f58e"
        },
        "date": 1793707088200,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 551.8083339775125,
            "unit": "iter/sec",
            "range": "stddev: 0.00003575218072188076",
            "extra": "mean: 1.8122234450354502 msec\nrounds: 564"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 182.89839899620077,
            "unit": "iter/sec",
            "range": "stddev: 0.000037464446459746505",
            "extra": "mean: 5.4675164216214505 msec\nrounds: 185"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 555.331869825774,
            "unit": "iter/sec",
            "range": "stddev: 0.00004645912273799706",
            "extra": "mean: 1.8007250336879337 msec\nrounds: 564"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 572.1164670266639,
            "unit": "iter/sec",
            "range": "stddev: 0.00008328282047038088",
            "extra": "mean: 1.7478958527397084 msec\nrounds: 584"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 566.1700535407423,
            "unit": "iter/sec",
            "range": "stddev: 0.000020005384114466863",
            "extra": "mean: 1.7662537849646949 msec\nrounds: 572"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 107809.34994046012,
            "unit": "iter/sec",
            "range": "stddev: 5.112487403470925e-7",
            "extra": "mean: 9.275633333771793 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 72186.00890658823,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016770914752912882",
            "extra": "mean: 13.853100000223625 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35909.60833517854,
            "unit": "iter/sec",
            "range": "stddev: 0.000004877803924047894",
            "extra": "mean: 27.847699999009972 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 65638.2213472473,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011337972292261994",
            "extra": "mean: 15.235025865641276 usec\nrounds: 67696"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 2565944.7828256283,
            "unit": "iter/sec",
            "range": "stddev: 9.157802348979206e-8",
            "extra": "mean: 389.7199997027201 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 107321.43949330493,
            "unit": "iter/sec",
            "range": "stddev: 8.593344716727544e-7",
            "extra": "mean: 9.317802712312512 usec\nrounds: 111198"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ff5766f23faf1199c414cea47a27ac8d9495ce1e",
          "message": "fix: re-index TrackedList child locations after items shift (merges PR #41, addresses #37)\n\nA child's stored location was set once when linked, so insert, pop,\nremove, del and length-changing slice edits left later children\nforwarding changes under their old index. Add\n_tracking_reindex_child_locations, which resets each linked child's\nlocation by identity, and call it after those mutations.\n\nAddresses #37\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T12:15:34Z",
          "tree_id": "e07991d6d093a2947d5bf1f3e89c5082f04bb8e2",
          "url": "https://github.com/endavis/pydatatracker/commit/ff5766f23faf1199c414cea47a27ac8d9495ce1e"
        },
        "date": 1793708189758,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 394.658456586456,
            "unit": "iter/sec",
            "range": "stddev: 0.000345930606090968",
            "extra": "mean: 2.5338364940900098 msec\nrounds: 423"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 127.26938842853295,
            "unit": "iter/sec",
            "range": "stddev: 0.0006751508810435731",
            "extra": "mean: 7.857348985074612 msec\nrounds: 134"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 401.96994021128637,
            "unit": "iter/sec",
            "range": "stddev: 0.0002657174286604754",
            "extra": "mean: 2.4877482119045338 msec\nrounds: 420"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 403.14600424569005,
            "unit": "iter/sec",
            "range": "stddev: 0.0004475429230335905",
            "extra": "mean: 2.4804909126435692 msec\nrounds: 435"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 416.9989357746907,
            "unit": "iter/sec",
            "range": "stddev: 0.000048781475145956786",
            "extra": "mean: 2.3980876549294394 msec\nrounds: 426"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 67395.43597414785,
            "unit": "iter/sec",
            "range": "stddev: 0.00000303634048633896",
            "extra": "mean: 14.837800001525164 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 46917.665750826956,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036866499775040823",
            "extra": "mean: 21.313933333999557 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26223.363618776868,
            "unit": "iter/sec",
            "range": "stddev: 0.000008845560219275447",
            "extra": "mean: 38.13393333279199 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 47655.07806912703,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028564993554347274",
            "extra": "mean: 20.984122584993564 usec\nrounds: 50259"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1480187.6875337895,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013597547042492",
            "extra": "mean: 675.5900001209625 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 78094.1199218201,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015966665602590501",
            "extra": "mean: 12.805061392600344 usec\nrounds: 81948"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a91fa82ad1549579612bd17a6e23694a3816d2ed",
          "message": "fix: update child locations in sort and reverse without raising (merges PR #42, addresses #38)\n\n* fix: update child locations in sort and reverse without raising\n\nTrackedList.sort() and reverse() looked up each child by its uuid key with\nlist.index, raising ValueError after the list had been reordered and\nrecording no change entry. They also wrote the key \"index\" instead of\n\"location\". Refresh each child's stored location by identity through a\nsmall private helper, so one update entry is recorded.\n\nAddresses #38\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n* refactor: reuse the #37 re-index helper in sort and reverse\n\nAfter rebasing on #37, TrackedList had two private helpers that reset\nchild locations by identity. sort() and reverse() now call\n_tracking_reindex_child_locations, and _tracking_refresh_child_locations\nis removed. The reverse test asserts the exact forwarded location (\"1:a\")\ninstead of a prefix.\n\nAddresses #38\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T12:22:58Z",
          "tree_id": "d76df5bf175a76eb4d4a21ac0c986544747f5538",
          "url": "https://github.com/endavis/pydatatracker/commit/a91fa82ad1549579612bd17a6e23694a3816d2ed"
        },
        "date": 1793708641770,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 612.8881245205556,
            "unit": "iter/sec",
            "range": "stddev: 0.000019024465100666567",
            "extra": "mean: 1.6316191487349678 msec\nrounds: 632"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 217.7115785036339,
            "unit": "iter/sec",
            "range": "stddev: 0.00003926315180252738",
            "extra": "mean: 4.5932329684675395 msec\nrounds: 222"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 616.3677423817633,
            "unit": "iter/sec",
            "range": "stddev: 0.000019255012519842267",
            "extra": "mean: 1.6224080710904956 msec\nrounds: 633"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 627.8625168588436,
            "unit": "iter/sec",
            "range": "stddev: 0.0000183318547526916",
            "extra": "mean: 1.5927053664597415 msec\nrounds: 644"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 614.7648007191248,
            "unit": "iter/sec",
            "range": "stddev: 0.00001836386741028927",
            "extra": "mean: 1.6266383482434976 msec\nrounds: 626"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 111843.47878112335,
            "unit": "iter/sec",
            "range": "stddev: 7.477294831694464e-7",
            "extra": "mean: 8.941066666542003 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 65688.49204265336,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018945702021080396",
            "extra": "mean: 15.223366664448198 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 27510.593869596916,
            "unit": "iter/sec",
            "range": "stddev: 0.0000087883613962446",
            "extra": "mean: 36.34963333543813 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 75309.70687462494,
            "unit": "iter/sec",
            "range": "stddev: 0.000001477960154950219",
            "extra": "mean: 13.278500760397232 usec\nrounds: 84168"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 2853351.961143619,
            "unit": "iter/sec",
            "range": "stddev: 6.548465491599678e-8",
            "extra": "mean: 350.46500173052664 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 127294.87202979454,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010360388193453843",
            "extra": "mean: 7.855775995170809 usec\nrounds: 141363"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b2b137369f81713d84f68023e38746aa98754c97",
          "message": "chore: synchronize with pyproject-template f4a9ff2 (merges PR #44, addresses #43)\n\nSyncs the following template improvements:\n- endavis/pyproject-template#1191 (ci: run macOS only on releases, the\n  full-matrix label and a nightly run)\n\nci.yml gains an all_os input (default false). Pull requests run Linux on\nboth Python bookends and Windows on the newest only. The full-matrix\nlabel, release.yml, testpypi.yml and the new nightly-matrix.yml pass\nall_os: true. A nightly failure opens or updates an issue labelled\nautomated.\n\nrelease.yml, testpypi.yml and docs/development/ci-cd-testing.md were\nmerged by hand to keep the pydatatracker substitutions. The sync point in\n.config/pyproject_template/settings.toml moves from f85f7a6 to f4a9ff2.\n\nAddresses #43\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T12:33:27Z",
          "tree_id": "64ae711a4c941d3e7c33a744570ea7040660b723",
          "url": "https://github.com/endavis/pydatatracker/commit/b2b137369f81713d84f68023e38746aa98754c97"
        },
        "date": 1793709268229,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 422.52219500981465,
            "unit": "iter/sec",
            "range": "stddev: 0.00006913582186153404",
            "extra": "mean: 2.3667395744187383 msec\nrounds: 430"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 136.40325632804402,
            "unit": "iter/sec",
            "range": "stddev: 0.0001728833246989181",
            "extra": "mean: 7.331203278571609 msec\nrounds: 140"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 422.06192110571345,
            "unit": "iter/sec",
            "range": "stddev: 0.00004640876642407255",
            "extra": "mean: 2.3693205901641408 msec\nrounds: 427"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 431.82181515642935,
            "unit": "iter/sec",
            "range": "stddev: 0.00008255240193046874",
            "extra": "mean: 2.315769988687917 msec\nrounds: 442"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 426.21613366525185,
            "unit": "iter/sec",
            "range": "stddev: 0.00004185109908985852",
            "extra": "mean: 2.346227467741508 msec\nrounds: 434"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 70145.41143822747,
            "unit": "iter/sec",
            "range": "stddev: 6.046208480744772e-7",
            "extra": "mean: 14.256099999935637 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 52283.38991514842,
            "unit": "iter/sec",
            "range": "stddev: 0.000003182068842518306",
            "extra": "mean: 19.126533333491125 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 33252.1979698206,
            "unit": "iter/sec",
            "range": "stddev: 0.000005018972738035943",
            "extra": "mean: 30.073200000420762 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 48235.21615614925,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023734531975025673",
            "extra": "mean: 20.731740825266634 usec\nrounds: 50819"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1823719.2930053337,
            "unit": "iter/sec",
            "range": "stddev: 6.819975884010199e-8",
            "extra": "mean: 548.3300000364011 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 79961.14610086915,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016585396295861324",
            "extra": "mean: 12.506073871659154 usec\nrounds: 82156"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "18ba412f06ee1d640bf6200af4939df66476c3e9",
          "message": "fix: keep a duplicated child linked when one copy is removed (merges PR #45, addresses #39)\n\ntrack_changes unlinked every trackable a method reported as removed,\neven when the same object was still held under another index or key,\nso the remaining copy stopped forwarding changes.\n\n- Add TrackBase._tracking_present_child_locations, overridden by\n  TrackedList (first index per uuid) and TrackedDict (first key per uuid)\n- In track_changes, keep a removed child that is still present linked\n  and move its stored location to the remaining occurrence; dedupe\n  removed items by identity\n- Rebuild TrackedList._tracking_reindex_child_locations on the new hook\n- Add list and dict regression tests for every removal path\n\nAddresses #39\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T13:13:08Z",
          "tree_id": "f0da69bae17becc814e105b0a70c336841cec442",
          "url": "https://github.com/endavis/pydatatracker/commit/18ba412f06ee1d640bf6200af4939df66476c3e9"
        },
        "date": 1793711643040,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 415.88950001085317,
            "unit": "iter/sec",
            "range": "stddev: 0.00014269662690875737",
            "extra": "mean: 2.4044848450703946 msec\nrounds: 426"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 136.13791195937594,
            "unit": "iter/sec",
            "range": "stddev: 0.00006924124297184254",
            "extra": "mean: 7.345492417265836 msec\nrounds: 139"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 413.1427329331044,
            "unit": "iter/sec",
            "range": "stddev: 0.00003205771544823523",
            "extra": "mean: 2.420470990498867 msec\nrounds: 421"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 433.4318265060734,
            "unit": "iter/sec",
            "range": "stddev: 0.00002900275705530348",
            "extra": "mean: 2.3071679070295215 msec\nrounds: 441"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 426.0625366763916,
            "unit": "iter/sec",
            "range": "stddev: 0.00003057337143095609",
            "extra": "mean: 2.3470732906975407 msec\nrounds: 430"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 65957.1146799375,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029300586840463265",
            "extra": "mean: 15.16136666760796 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 53257.02193732577,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016558688666677504",
            "extra": "mean: 18.77686666702516 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 34695.999436438426,
            "unit": "iter/sec",
            "range": "stddev: 0.000004772130432703308",
            "extra": "mean: 28.821766665979947 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 47880.927623786694,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025865213840883208",
            "extra": "mean: 20.885142574038426 usec\nrounds: 50465"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1779296.1104690826,
            "unit": "iter/sec",
            "range": "stddev: 1.0827389236622919e-7",
            "extra": "mean: 562.0199999967213 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 75820.91847678601,
            "unit": "iter/sec",
            "range": "stddev: 0.000001947884010524188",
            "extra": "mean: 13.188972385057149 usec\nrounds: 80174"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "989ebb7fb5663c282c0a7af265842ee9c0eb0286",
          "message": "feat: add a hook to convert items on insert in tracked containers (merges PR #46, addresses #6)\n\nSubclasses of TrackedList and TrackedDict had to override every mutating\nmethod to wrap or reject incoming values. One overridable method now\ncovers every path that stores a value.\n\n- Add TrackBase._tracking_convert_item(value, location); the default\n  delegates to _tracking_convert_value. It runs whatever\n  tracking_auto_convert is set to\n- Route construction, append, insert, extend/+=, item and slice\n  assignment, update/|= and setdefault through _tracking_store_item,\n  which links a newly created tracked result as a child\n- Batch inserts go through _tracking_store_items, which unlinks children\n  it added if the hook raises, so a rejected insert leaves the container\n  unchanged\n- *= does not call the hook; it only repeats existing items\n- Document the hook in docs/usage/basics.md and add\n  tests/test_convert_item_hook.py (also selected for mutmut)\n\nAddresses #6\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T13:33:07Z",
          "tree_id": "4ea88b212ced5d74961b5de14761cb950d53c1c1",
          "url": "https://github.com/endavis/pydatatracker/commit/989ebb7fb5663c282c0a7af265842ee9c0eb0286"
        },
        "date": 1793712855147,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 610.3962793922677,
            "unit": "iter/sec",
            "range": "stddev: 0.00001896713609739333",
            "extra": "mean: 1.6382799728000235 msec\nrounds: 625"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 213.51925627392595,
            "unit": "iter/sec",
            "range": "stddev: 0.00009313304652309124",
            "extra": "mean: 4.68341833636349 msec\nrounds: 220"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 609.7380063080803,
            "unit": "iter/sec",
            "range": "stddev: 0.000019765895469904632",
            "extra": "mean: 1.640048659677503 msec\nrounds: 620"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 624.6153151652002,
            "unit": "iter/sec",
            "range": "stddev: 0.000021004744216951527",
            "extra": "mean: 1.6009853996863923 msec\nrounds: 638"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 612.2432690275139,
            "unit": "iter/sec",
            "range": "stddev: 0.00002054731712610222",
            "extra": "mean: 1.6333376789726055 msec\nrounds: 623"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 104979.16164891921,
            "unit": "iter/sec",
            "range": "stddev: 6.657096348055813e-7",
            "extra": "mean: 9.525699998865397 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 62419.504844889954,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025851170777017575",
            "extra": "mean: 16.020633333842703 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 25915.665241789713,
            "unit": "iter/sec",
            "range": "stddev: 0.000005726429910808509",
            "extra": "mean: 38.58670000056463 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 75212.8508195736,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014154753997672277",
            "extra": "mean: 13.29560027446476 usec\nrounds: 83057"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 3011549.290619783,
            "unit": "iter/sec",
            "range": "stddev: 6.06735395480414e-8",
            "extra": "mean: 332.055000100695 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 129014.41514134889,
            "unit": "iter/sec",
            "range": "stddev: 9.234941873319677e-7",
            "extra": "mean: 7.751071838789445 usec\nrounds: 140509"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fa517bbd2aa11074100a213ad3655393d4d9324c",
          "message": "fix: reject out-of-range list item assignment before converting (merges PR #48, addresses #47)\n\nTrackedList.__setitem__ swallowed the IndexError from reading the old\nitem, converted and linked the new value, then failed in the store. The\nvalue never reached the list but stayed registered as a child, with the\nlist subscribed to it.\n\nRaise IndexError before conversion, so nothing is converted, linked or\nrecorded. In-range assignment, including over an existing None, is\nunchanged.\n\nAddresses #47\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T13:53:10Z",
          "tree_id": "bb7a4cc36b7e595f49ce0b82640a7b09e48f19c6",
          "url": "https://github.com/endavis/pydatatracker/commit/fa517bbd2aa11074100a213ad3655393d4d9324c"
        },
        "date": 1793714045872,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 756.1504879631708,
            "unit": "iter/sec",
            "range": "stddev: 0.000044131224071714845",
            "extra": "mean: 1.3224880707194706 msec\nrounds: 806"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 256.27684285756544,
            "unit": "iter/sec",
            "range": "stddev: 0.00005808326107641736",
            "extra": "mean: 3.9020302765154007 msec\nrounds: 264"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 743.8695810344484,
            "unit": "iter/sec",
            "range": "stddev: 0.00010732059678879974",
            "extra": "mean: 1.3443216734435741 msec\nrounds: 787"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 779.0700317468318,
            "unit": "iter/sec",
            "range": "stddev: 0.00011098482344864139",
            "extra": "mean: 1.283581654088014 msec\nrounds: 795"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 752.8932712091397,
            "unit": "iter/sec",
            "range": "stddev: 0.00022255198020331826",
            "extra": "mean: 1.3282095062345411 msec\nrounds: 802"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 146198.83040689287,
            "unit": "iter/sec",
            "range": "stddev: 5.687600545634288e-7",
            "extra": "mean: 6.840000000115272 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 88924.45867609467,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032110771615534082",
            "extra": "mean: 11.245499999527434 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32311.952514853092,
            "unit": "iter/sec",
            "range": "stddev: 0.000011309170359168158",
            "extra": "mean: 30.948299999522533 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 88842.64888557672,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011097173926460732",
            "extra": "mean: 11.255855296344574 usec\nrounds: 91601"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 3192236.4788648696,
            "unit": "iter/sec",
            "range": "stddev: 4.51177398077368e-8",
            "extra": "mean: 313.2600001976016 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 137334.8238954686,
            "unit": "iter/sec",
            "range": "stddev: 0.0000044829327996678516",
            "extra": "mean: 7.281474367791397 usec\nrounds: 148368"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "26fe0fa4200f8f97729cfd41efe5cd759674a0f2",
          "message": "fix: stop TrackedAttr forwarding from overwritten or deleted children (merges PR #49, addresses #31)\n\nReplacing a monitored TrackedAttr attribute never unlinked the old child,\nso its later changes kept landing raw in the parent log. Deleting the\nattribute made any later change to the old child raise AttributeError,\nbecause the observer called getattr on every monitored name.\n\n- Re-home forwarded entries through the child map, as TrackedDict and\n  TrackedList do, instead of scanning attributes with getattr\n- Release the old child after an assignment stores a different object:\n  unlink it, or relocate it if another monitored attribute still holds it\n- Add __delattr__ with the same unlink-or-relocate rule; it records no\n  change entry\n- Add _tracking_present_child_locations for TrackedAttr\n\nThe raw construction entries the issue also reports were already fixed\nby #24; tests now pin that.\n\nAddresses #31\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T14:12:20Z",
          "tree_id": "ed9372012e04677b8a4d0f0cef2030e8e88c4235",
          "url": "https://github.com/endavis/pydatatracker/commit/26fe0fa4200f8f97729cfd41efe5cd759674a0f2"
        },
        "date": 1793715199463,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 408.40642045935186,
            "unit": "iter/sec",
            "range": "stddev: 0.0001559514176975322",
            "extra": "mean: 2.4485413301663033 msec\nrounds: 421"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 133.83806762213996,
            "unit": "iter/sec",
            "range": "stddev: 0.00016331516515426828",
            "extra": "mean: 7.471715766423517 msec\nrounds: 137"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 408.9106598836388,
            "unit": "iter/sec",
            "range": "stddev: 0.000042041879731906523",
            "extra": "mean: 2.4455219638552927 msec\nrounds: 415"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 424.6851042204458,
            "unit": "iter/sec",
            "range": "stddev: 0.00005078779119386572",
            "extra": "mean: 2.354685836781597 msec\nrounds: 435"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 415.58293625240543,
            "unit": "iter/sec",
            "range": "stddev: 0.00006205738359712662",
            "extra": "mean: 2.406258565420615 msec\nrounds: 428"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 66405.17783647441,
            "unit": "iter/sec",
            "range": "stddev: 7.607199374044976e-7",
            "extra": "mean: 15.059066665893775 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 51808.72907982393,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013737625577794834",
            "extra": "mean: 19.301766666757203 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 29048.543989730715,
            "unit": "iter/sec",
            "range": "stddev: 0.00000551975640968951",
            "extra": "mean: 34.42513333382635 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 48680.2805029916,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026329790127741637",
            "extra": "mean: 20.542198805500842 usec\nrounds: 50899"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1741159.2639911394,
            "unit": "iter/sec",
            "range": "stddev: 6.190315905631995e-8",
            "extra": "mean: 574.3299999494411 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 78528.5769416273,
            "unit": "iter/sec",
            "range": "stddev: 0.000001732243531393621",
            "extra": "mean: 12.734217770727344 usec\nrounds: 81820"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0db0e9eb9c7fb10cae5ed451ddb143cdceba7642",
          "message": "refactor: skip the TrackedList child reindex when no children are linked (merges PR #74, addresses #64)\n\n_tracking_reindex_child_locations scanned the whole list on every shifting\nmutation even when no child was linked. It now returns early when\n_tracking_child_tracked_items is empty. Behavior with children is unchanged.\n\nAdds insert(0)/pop(0) benchmarks (no children, 1k/10k/20k items) and tests\nthat the scan is skipped without children and locations stay correct with them.\n\ndoit benchmark_compare vs saved baseline (mean ns, before -> after):\ninsert(0) 1k: 37,995 -> 8,872; 10k: 341,423 -> 15,315; 20k: 655,271 -> 26,644\npop(0)    1k: 40,648 -> 11,058; 10k: 330,093 -> 15,562; 20k: 655,523 -> 22,483\n\nAddresses #64\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T14:48:06Z",
          "tree_id": "ad93c50d6cd9184524a26edcdf04e2770e21ab4d",
          "url": "https://github.com/endavis/pydatatracker/commit/0db0e9eb9c7fb10cae5ed451ddb143cdceba7642"
        },
        "date": 1793717354819,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 805.3244547416803,
            "unit": "iter/sec",
            "range": "stddev: 0.000015325325469280877",
            "extra": "mean: 1.2417355441177615 msec\nrounds: 816"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 261.70871334587474,
            "unit": "iter/sec",
            "range": "stddev: 0.0001662410655762585",
            "extra": "mean: 3.821042055555858 msec\nrounds: 270"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 808.2451117625274,
            "unit": "iter/sec",
            "range": "stddev: 0.00003353204109740079",
            "extra": "mean: 1.2372484354644793 msec\nrounds: 829"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 838.3680350317127,
            "unit": "iter/sec",
            "range": "stddev: 0.000021168654727414175",
            "extra": "mean: 1.192793568235427 msec\nrounds: 850"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 824.6832538361451,
            "unit": "iter/sec",
            "range": "stddev: 0.0000205519136156362",
            "extra": "mean: 1.2125867663109942 msec\nrounds: 843"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 155795.5961473572,
            "unit": "iter/sec",
            "range": "stddev: 2.7963391489865763e-7",
            "extra": "mean: 6.418666667921494 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 110320.07531585773,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011949742663647074",
            "extra": "mean: 9.064533333003055 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 36709.73126020397,
            "unit": "iter/sec",
            "range": "stddev: 0.000008242734743742246",
            "extra": "mean: 27.240733333400158 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 133494.71361827297,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023554457805039367",
            "extra": "mean: 7.490933332832128 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 92277.31177278655,
            "unit": "iter/sec",
            "range": "stddev: 0.000002006214626427058",
            "extra": "mean: 10.836900000536314 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 76972.2207255085,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033080025239634753",
            "extra": "mean: 12.991700000005343 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 102531.85323121648,
            "unit": "iter/sec",
            "range": "stddev: 0.000007490322391432157",
            "extra": "mean: 9.753066666462473 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 82889.64349486346,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027158749868177656",
            "extra": "mean: 12.06423333286466 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 77914.79238216142,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020197104733690515",
            "extra": "mean: 12.834533333479687 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 90303.10345840217,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014192994395499589",
            "extra": "mean: 11.07381653234816 usec\nrounds: 96284"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 3312903.7613198822,
            "unit": "iter/sec",
            "range": "stddev: 3.23661138874679e-8",
            "extra": "mean: 301.8499998930224 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 144067.91391078758,
            "unit": "iter/sec",
            "range": "stddev: 6.553979462283893e-7",
            "extra": "mean: 6.9411708190571755 usec\nrounds: 153847"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "44d76f407cd6310772b51a76bb102417d76752dc",
          "message": "refactor: hoist the per-call imports out of _tracking_is_trackable (merges PR #75, addresses #63)\n\nCache the TrackedDict, TrackedList and TrackedAttr classes in a lazily\nfilled module-level tuple instead of importing them on every call.\nReturn values are unchanged; a new test pins them for each input kind.\n\nBenchmark (mean, doit benchmark_compare equivalent, vs baseline):\ntrackeddict_default -32%, trackeddict_snapshots -20%,\ntrackedlist_append -36%, trackedlist_append_capped -32%,\nappend_with_history[100] -21%, trackedattr_create_monitored -17%.\nappend_with_history[10000] and trackedattr_update read slower but\nare within noise (min unchanged; not re-run).\n\nAddresses #63\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T14:55:51Z",
          "tree_id": "0cb831e7f9781e0ce1ecda6e645c5bce6025543d",
          "url": "https://github.com/endavis/pydatatracker/commit/44d76f407cd6310772b51a76bb102417d76752dc"
        },
        "date": 1793717810039,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 572.545058620724,
            "unit": "iter/sec",
            "range": "stddev: 0.00003406282423394887",
            "extra": "mean: 1.7465874256412692 msec\nrounds: 585"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 161.45618912149752,
            "unit": "iter/sec",
            "range": "stddev: 0.00012284237080308272",
            "extra": "mean: 6.19363064024439 msec\nrounds: 164"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 566.4461445108715,
            "unit": "iter/sec",
            "range": "stddev: 0.00003991782509881644",
            "extra": "mean: 1.7653928969072672 msec\nrounds: 582"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 595.5483661738139,
            "unit": "iter/sec",
            "range": "stddev: 0.000030763515827316384",
            "extra": "mean: 1.679124747540899 msec\nrounds: 610"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 582.1279606162283,
            "unit": "iter/sec",
            "range": "stddev: 0.00012626039174327898",
            "extra": "mean: 1.7178353689477848 msec\nrounds: 599"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 91961.35171972768,
            "unit": "iter/sec",
            "range": "stddev: 6.157016035182415e-7",
            "extra": "mean: 10.87413333209497 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 64599.34410696266,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028902743773651345",
            "extra": "mean: 15.48003333198267 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 25651.264223285278,
            "unit": "iter/sec",
            "range": "stddev: 0.000007741960546402721",
            "extra": "mean: 38.98443333222682 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 63676.692201224774,
            "unit": "iter/sec",
            "range": "stddev: 0.000007958863988725936",
            "extra": "mean: 15.704333335027817 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 45229.97179150492,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029328329564958165",
            "extra": "mean: 22.10923333336723 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 29691.94606026078,
            "unit": "iter/sec",
            "range": "stddev: 0.000009082705551515014",
            "extra": "mean: 33.67916666595268 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 57196.56744239342,
            "unit": "iter/sec",
            "range": "stddev: 0.0000063252630729578665",
            "extra": "mean: 17.48356666695372 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 39974.309842739436,
            "unit": "iter/sec",
            "range": "stddev: 0.000006035104706877835",
            "extra": "mean: 25.016066667168012 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 24411.897056270514,
            "unit": "iter/sec",
            "range": "stddev: 0.000009854770620128046",
            "extra": "mean: 40.96363333398282 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 58706.2007524159,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022798056591840917",
            "extra": "mean: 17.033975750148468 usec\nrounds: 61691"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 1863707.0987896095,
            "unit": "iter/sec",
            "range": "stddev: 7.630555989907383e-8",
            "extra": "mean: 536.5650002886468 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 77218.55152276816,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017106383010310108",
            "extra": "mean: 12.950255868308362 usec\nrounds: 80432"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5bd6c54d9a74e37b5d30fea277edff7c58d3e818",
          "message": "feat: add benchmarks comparing tracked containers against the standard library (merges PR #78, addresses #50)\n\nNothing measured the overhead of tracking against plain dict, list and\nobjects. Add paired plain/tracked benchmarks and a docs page with the\nmeasured ratios.\n\n- tests/benchmarks/test_bench_vs_stdlib.py: table-driven cases, each\n  timing the plain and tracked type in one pytest-benchmark group, so\n  the (x.xx) column is the tracked/plain ratio. Reads use a prebuilt\n  container with an inner loop; writes use benchmark.pedantic with a\n  fresh container and a fixed batch per round. Covers dict, list and\n  TrackedAttr reads, writes, construction, nested auto-convert writes\n  and the costly options (snapshots, stack capture, max_changes,\n  observer)\n- Parity tests check every side ends in the same state and that each\n  tracked write records entries without accumulating across rounds\n- docs/usage/performance.md: overhead tables from one real run, how to\n  reproduce, and the environment; added to the nav and index\n- benchmark.yml ignores the comparison file, so its microsecond-scale\n  series don't trip the CI regression alert\n\nAddresses #50\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T15:19:39Z",
          "tree_id": "35ac465035127af2fc8a52549b6ffe6225902385",
          "url": "https://github.com/endavis/pydatatracker/commit/5bd6c54d9a74e37b5d30fea277edff7c58d3e818"
        },
        "date": 1793719243789,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 652.2547988698274,
            "unit": "iter/sec",
            "range": "stddev: 0.000026109305125572998",
            "extra": "mean: 1.5331431853513633 msec\nrounds: 669"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 204.52712812743908,
            "unit": "iter/sec",
            "range": "stddev: 0.000048606786211676026",
            "extra": "mean: 4.889326952153304 msec\nrounds: 209"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 651.0705193337159,
            "unit": "iter/sec",
            "range": "stddev: 0.000024247301546580813",
            "extra": "mean: 1.5359319310347013 msec\nrounds: 667"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 683.0667084813573,
            "unit": "iter/sec",
            "range": "stddev: 0.000019132270601069614",
            "extra": "mean: 1.463985856115388 msec\nrounds: 695"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 668.1095023636453,
            "unit": "iter/sec",
            "range": "stddev: 0.000015528659554410217",
            "extra": "mean: 1.4967606304987262 msec\nrounds: 682"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 116935.81393512618,
            "unit": "iter/sec",
            "range": "stddev: 6.633828760110086e-7",
            "extra": "mean: 8.551699999751843 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 71811.7383318899,
            "unit": "iter/sec",
            "range": "stddev: 0.000002409666639680787",
            "extra": "mean: 13.925300002881613 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 22702.02532358915,
            "unit": "iter/sec",
            "range": "stddev: 0.000007990915944686908",
            "extra": "mean: 44.048933332874185 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 97936.79812643798,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031310985447146944",
            "extra": "mean: 10.21066666595516 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 55245.56654588275,
            "unit": "iter/sec",
            "range": "stddev: 0.000005799805590128051",
            "extra": "mean: 18.100999999148826 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34339.75524896322,
            "unit": "iter/sec",
            "range": "stddev: 0.000007941612134681882",
            "extra": "mean: 29.12076666679771 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 84241.74010095134,
            "unit": "iter/sec",
            "range": "stddev: 0.00000398399350362619",
            "extra": "mean: 11.870599999497244 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 63217.78527311549,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026447432738380777",
            "extra": "mean: 15.818333332617838 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 36871.38890768571,
            "unit": "iter/sec",
            "range": "stddev: 0.000005017856885431013",
            "extra": "mean: 27.121300000487736 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 68130.74830335502,
            "unit": "iter/sec",
            "range": "stddev: 0.000001659477287266705",
            "extra": "mean: 14.6776605996966 usec\nrounds: 74941"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 2198067.9014007077,
            "unit": "iter/sec",
            "range": "stddev: 8.069155887815524e-8",
            "extra": "mean: 454.9449993618282 nsec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 92331.99941779465,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023402728992423386",
            "extra": "mean: 10.83048137488156 usec\nrounds: 101771"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "79fc183b198efffe3008cbc7685b63c412963d98",
          "message": "fix: register monitored attributes that are not set yet (merges PR #80, addresses #76)\n\ntracking_add_attribute_to_monitor only registered an attribute that\nalready existed. Called before the attribute was set, it silently did\nnothing, so every later write went untracked.\n\n- Register an unset name straight away; its first assignment records\n  the same `start monitoring` entry (with the same value) that the\n  set-then-monitor order records, so the log no longer depends on call\n  order. Later writes record `update`\n- The first assignment raises RuntimeError while the whole object is\n  locked, as a declared field's does\n- A declared field that is still unset keeps its declared path\n- Move the start-monitoring body into _tracking_start_monitoring\n- _tracking_known_uuids_tree skips a monitored name that is unset\n\ntests/benchmarks/test_bench_trackedattr.py monitors before setting, so\nits TrackedAttr benchmarks now time tracked writes and jump\n(update 0.27 -> 5.9 us mean locally); #77 owns that benchmark.\n\nAddresses #76\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T15:30:57Z",
          "tree_id": "329766b0a5e393ca7cd3554a36b8177eb2a923da",
          "url": "https://github.com/endavis/pydatatracker/commit/79fc183b198efffe3008cbc7685b63c412963d98"
        },
        "date": 1793719924653,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 747.127320292773,
            "unit": "iter/sec",
            "range": "stddev: 0.00004154649644225038",
            "extra": "mean: 1.3384599556714578 msec\nrounds: 767"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 221.12776264587112,
            "unit": "iter/sec",
            "range": "stddev: 0.000034799670031125916",
            "extra": "mean: 4.522272500000225 msec\nrounds: 224"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 749.3863463784429,
            "unit": "iter/sec",
            "range": "stddev: 0.00002255014354809936",
            "extra": "mean: 1.334425166448117 msec\nrounds: 763"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 781.2025763304508,
            "unit": "iter/sec",
            "range": "stddev: 0.000016652821677747353",
            "extra": "mean: 1.28007770365698 msec\nrounds: 793"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 767.4756851711114,
            "unit": "iter/sec",
            "range": "stddev: 0.00001912593768852221",
            "extra": "mean: 1.3029728750000027 msec\nrounds: 776"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 141157.87094958185,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013249593863405215",
            "extra": "mean: 7.084266667334305 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 90283.12788831728,
            "unit": "iter/sec",
            "range": "stddev: 0.000001218157764978263",
            "extra": "mean: 11.076266666757798 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 38197.82654468887,
            "unit": "iter/sec",
            "range": "stddev: 0.0000050114039180456805",
            "extra": "mean: 26.17949999930147 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 109653.53139666554,
            "unit": "iter/sec",
            "range": "stddev: 0.000002103572960986804",
            "extra": "mean: 9.119633332943522 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 59310.10486104738,
            "unit": "iter/sec",
            "range": "stddev: 0.000002429365672591096",
            "extra": "mean: 16.86053333311103 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 41858.10938027398,
            "unit": "iter/sec",
            "range": "stddev: 0.000003391114878359024",
            "extra": "mean: 23.890233333645483 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 97627.33045069361,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037840457588289004",
            "extra": "mean: 10.243033332812956 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 59498.78225877348,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023438532213657833",
            "extra": "mean: 16.80706666652062 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 48597.555541876216,
            "unit": "iter/sec",
            "range": "stddev: 0.000002616821935843023",
            "extra": "mean: 20.577166667123947 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26043.921971052067,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022003205029397974",
            "extra": "mean: 38.39667470634816 usec\nrounds: 27074"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 121969.88685313384,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019940095562660474",
            "extra": "mean: 8.198745000100871 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 102136.11003669172,
            "unit": "iter/sec",
            "range": "stddev: 9.183798207393513e-7",
            "extra": "mean: 9.79085653096399 usec\nrounds: 106225"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2a059e916884a3e94ac24c2e259d0e2083a29c5f",
          "message": "fix: copy tree and stack lists in ChangeLogEntry.copy (merges PR #81, addresses #52)\n\nThe copy shared its tree list with the original, so each observer's\nadd_to_tree on the forwarded copy also rewrote the child's own entry.\nCopy the tree and stack lists so each entry owns its own.\n\nAddresses #52\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T15:56:06Z",
          "tree_id": "1e0f5f85b82daf5d7348262431657555af622d74",
          "url": "https://github.com/endavis/pydatatracker/commit/2a059e916884a3e94ac24c2e259d0e2083a29c5f"
        },
        "date": 1793721425960,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 1014.4530630789958,
            "unit": "iter/sec",
            "range": "stddev: 0.00002645009686509246",
            "extra": "mean: 985.7528518518848 usec\nrounds: 1053"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 299.0179654825227,
            "unit": "iter/sec",
            "range": "stddev: 0.0002477596642750037",
            "extra": "mean: 3.344280663492271 msec\nrounds: 315"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 1034.818616745392,
            "unit": "iter/sec",
            "range": "stddev: 0.00001598471730870904",
            "extra": "mean: 966.3529277672834 usec\nrounds: 1066"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 1055.608319929214,
            "unit": "iter/sec",
            "range": "stddev: 0.000040125510494294446",
            "extra": "mean: 947.3210670289687 usec\nrounds: 1104"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1055.793506182225,
            "unit": "iter/sec",
            "range": "stddev: 0.000013848890773140617",
            "extra": "mean: 947.1549068491853 usec\nrounds: 1095"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 190311.85767500932,
            "unit": "iter/sec",
            "range": "stddev: 3.052570123017995e-7",
            "extra": "mean: 5.254533333953759 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 119196.14122089298,
            "unit": "iter/sec",
            "range": "stddev: 0.000002699812122324389",
            "extra": "mean: 8.389533333523028 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35346.59694738633,
            "unit": "iter/sec",
            "range": "stddev: 0.000010260333764658635",
            "extra": "mean: 28.291266666731946 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 151978.76349743395,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034802258521389527",
            "extra": "mean: 6.57986666681154 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 114386.37429962937,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024351934454328866",
            "extra": "mean: 8.742299999653369 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 70533.96563551725,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026063933548665994",
            "extra": "mean: 14.177566665788769 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 147966.93433312373,
            "unit": "iter/sec",
            "range": "stddev: 0.000002950806738192533",
            "extra": "mean: 6.75826666617733 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 104500.8516808011,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031291408121879385",
            "extra": "mean: 9.5693000001044 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 67234.57471268592,
            "unit": "iter/sec",
            "range": "stddev: 0.000004222038166836651",
            "extra": "mean: 14.873299998896528 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 35316.90316154085,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015523337452447977",
            "extra": "mean: 28.31505342996701 usec\nrounds: 36983"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 176712.16416157907,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014882444054553217",
            "extra": "mean: 5.658919999902423 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 139311.08213038126,
            "unit": "iter/sec",
            "range": "stddev: 6.545306902653572e-7",
            "extra": "mean: 7.178179831121403 usec\nrounds: 143062"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3ece3692e0fb167afd09c3b723b04b4920839094",
          "message": "fix: run every observer, then raise, and guard the async queue observer (merges PR #82, addresses #53)\n\nA raising observer used to stop the notification loop, so later observers\nnever ran. Now every observer runs; afterwards a single failure is re-raised\nas the original exception and several are raised as an ExceptionGroup. Each\nexception carries a note that the mutation and change entry were already\ncommitted. async_queue_observer now checks for a running event loop before\ncreating its coroutine, so it raises a clear RuntimeError with no\n\"never awaited\" warning.\n\nAddresses #53\n\nBREAKING CHANGE: when two or more observers raise, the caller now gets an\nExceptionGroup instead of the first exception, and observers after a failing\none now run. Use `except*` around mutations whose observers may fail; do not\nretry, the mutation was already applied.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T16:00:16Z",
          "tree_id": "4fe30d1102f67c47b79e3bc869698a16a5583069",
          "url": "https://github.com/endavis/pydatatracker/commit/3ece3692e0fb167afd09c3b723b04b4920839094"
        },
        "date": 1793721681158,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 570.8416522968747,
            "unit": "iter/sec",
            "range": "stddev: 0.00011071577867762696",
            "extra": "mean: 1.7517992879046869 msec\nrounds: 587"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 169.00002263613283,
            "unit": "iter/sec",
            "range": "stddev: 0.00009364248510201793",
            "extra": "mean: 5.917158970759784 msec\nrounds: 171"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 576.2099809544039,
            "unit": "iter/sec",
            "range": "stddev: 0.000018553385926759493",
            "extra": "mean: 1.7354784419798708 msec\nrounds: 586"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 584.6237378470607,
            "unit": "iter/sec",
            "range": "stddev: 0.0000400250199548779",
            "extra": "mean: 1.7105018754158128 msec\nrounds: 602"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 573.2022495183701,
            "unit": "iter/sec",
            "range": "stddev: 0.000021483456280623182",
            "extra": "mean: 1.7445849189186615 msec\nrounds: 592"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 109452.30067682966,
            "unit": "iter/sec",
            "range": "stddev: 5.158263947775645e-7",
            "extra": "mean: 9.136400000879044 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 68524.59690236185,
            "unit": "iter/sec",
            "range": "stddev: 0.000003137930334897838",
            "extra": "mean: 14.59330000036137 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 33133.90404491883,
            "unit": "iter/sec",
            "range": "stddev: 0.000005337398125212513",
            "extra": "mean: 30.18056666803659 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 84401.00607677626,
            "unit": "iter/sec",
            "range": "stddev: 0.000003237803879067147",
            "extra": "mean: 11.84819999764386 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 44145.69255977282,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033665178549351676",
            "extra": "mean: 22.652266665564486 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 35326.24375095248,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034750355245737796",
            "extra": "mean: 28.307566664883176 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 77304.84391303553,
            "unit": "iter/sec",
            "range": "stddev: 0.000004201731632910518",
            "extra": "mean: 12.935800001419768 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 44293.45298311214,
            "unit": "iter/sec",
            "range": "stddev: 0.000004308198984237206",
            "extra": "mean: 22.576700000816647 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 36246.767997195806,
            "unit": "iter/sec",
            "range": "stddev: 0.0000047789875951749745",
            "extra": "mean: 27.588666666152523 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 20057.292195037695,
            "unit": "iter/sec",
            "range": "stddev: 0.000002658355096012945",
            "extra": "mean: 49.85717863986678 usec\nrounds: 20880"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 96106.85543983901,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015125598449323696",
            "extra": "mean: 10.405085000684267 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 80830.84756942946,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011712917412114176",
            "extra": "mean: 12.371514465947577 usec\nrounds: 84474"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c0654945f96480c8eefb3d55b4fb927a4a1378ce",
          "message": "fix: raise on assignment to a locked TrackedAttr and make locks idempotent (merges PR #83, addresses #54)\n\nfix: raise on assignment to a locked TrackedAttr and make unlock idempotent\n\nA globally locked TrackedAttr skipped the write for a monitored attribute\nthat was not individually locked, yet still logged an update for a value\nthat was never stored. It now raises RuntimeError and stores and logs\nnothing. Locked attribute names are kept in a set, so lock(); lock();\nunlock() fully unlocks.\n\nAddresses #54\n\nBREAKING CHANGE: assigning a monitored attribute on a locked TrackedAttr\nnow raises RuntimeError instead of being silently dropped. Unlock the\nobject first (or stop monitoring the attribute) before assigning to it.\nAssigning an unmonitored attribute is unchanged.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T16:09:29Z",
          "tree_id": "49ae1dbd5c6ec6c728a6df34aa53c55e6106f9bf",
          "url": "https://github.com/endavis/pydatatracker/commit/c0654945f96480c8eefb3d55b4fb927a4a1378ce"
        },
        "date": 1793722231164,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 567.7059286195826,
            "unit": "iter/sec",
            "range": "stddev: 0.00002448811169430447",
            "extra": "mean: 1.7614753512114472 msec\nrounds: 578"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 166.6690947099241,
            "unit": "iter/sec",
            "range": "stddev: 0.00006538181787537996",
            "extra": "mean: 5.999912591716119 msec\nrounds: 169"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 558.3086190497235,
            "unit": "iter/sec",
            "range": "stddev: 0.000048013466337007885",
            "extra": "mean: 1.7911240591307067 msec\nrounds: 575"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 600.3516541235933,
            "unit": "iter/sec",
            "range": "stddev: 0.00003511398726633263",
            "extra": "mean: 1.6656904218242259 msec\nrounds: 614"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 589.8630452259256,
            "unit": "iter/sec",
            "range": "stddev: 0.00004428913317119435",
            "extra": "mean: 1.6953087807305953 msec\nrounds: 602"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 87484.21638443634,
            "unit": "iter/sec",
            "range": "stddev: 0.000004160160503505146",
            "extra": "mean: 11.430633333967913 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 63347.269737727285,
            "unit": "iter/sec",
            "range": "stddev: 0.00000318048983660089",
            "extra": "mean: 15.785999998740863 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31867.871554605208,
            "unit": "iter/sec",
            "range": "stddev: 0.000009222053873892874",
            "extra": "mean: 31.37956666752946 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 72005.12677226934,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029072648638312525",
            "extra": "mean: 13.887899998602885 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 39716.84536993216,
            "unit": "iter/sec",
            "range": "stddev: 0.000005875673847787143",
            "extra": "mean: 25.17823333363367 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 22087.21209360644,
            "unit": "iter/sec",
            "range": "stddev: 0.000007866722378202202",
            "extra": "mean: 45.27506666581379 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 58245.867459977584,
            "unit": "iter/sec",
            "range": "stddev: 0.000007146412340495386",
            "extra": "mean: 17.16859999874032 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 32606.427378500728,
            "unit": "iter/sec",
            "range": "stddev: 0.0000069521047192221545",
            "extra": "mean: 30.66880000043663 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 20966.118752291484,
            "unit": "iter/sec",
            "range": "stddev: 0.000010465470426610978",
            "extra": "mean: 47.69599999955669 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 18884.157422873577,
            "unit": "iter/sec",
            "range": "stddev: 0.000004905732160669652",
            "extra": "mean: 52.95444099553748 usec\nrounds: 20007"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 82300.59799376181,
            "unit": "iter/sec",
            "range": "stddev: 0.00000398260421784168",
            "extra": "mean: 12.150580000351852 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 68855.05110522245,
            "unit": "iter/sec",
            "range": "stddev: 0.000004838906977495938",
            "extra": "mean: 14.523262766471943 usec\nrounds: 79466"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fb94dd69c918d14643a8ea6062b7f90bce17ebd9",
          "message": "fix: store and log non-negative indexes for negative TrackedList indexes (merges PR #84, addresses #55)\n\nfix: normalize negative TrackedList indexes in stored and logged locations (addresses #55)\n\nNegative int indexes in __setitem__, __delitem__, pop and insert are now\nnormalized after the bounds check, so stored child locations and logged\nchange locations are the actual non-negative index. insert clamps like\nlist.insert.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdzAvfEq6Sfm5kBX5t\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-03T16:13:39Z",
          "tree_id": "34e707b7ae4a873b215ac8db975e7fe5316b821e",
          "url": "https://github.com/endavis/pydatatracker/commit/fb94dd69c918d14643a8ea6062b7f90bce17ebd9"
        },
        "date": 1793722498081,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 742.666947494787,
            "unit": "iter/sec",
            "range": "stddev: 0.000034443785448607666",
            "extra": "mean: 1.3464985931759395 msec\nrounds: 762"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 220.87372769626558,
            "unit": "iter/sec",
            "range": "stddev: 0.00003708036856417858",
            "extra": "mean: 4.527473730941643 msec\nrounds: 223"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 751.3241414358863,
            "unit": "iter/sec",
            "range": "stddev: 0.000036533127365397225",
            "extra": "mean: 1.3309834528794178 msec\nrounds: 764"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 774.5900656040832,
            "unit": "iter/sec",
            "range": "stddev: 0.000013912584898633499",
            "extra": "mean: 1.2910054548919696 msec\nrounds: 787"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 763.6205542927182,
            "unit": "iter/sec",
            "range": "stddev: 0.000028593769863899564",
            "extra": "mean: 1.3095509207792626 msec\nrounds: 770"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 140633.13035025776,
            "unit": "iter/sec",
            "range": "stddev: 0.000001468671720792859",
            "extra": "mean: 7.110700000130995 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 93166.25519441473,
            "unit": "iter/sec",
            "range": "stddev: 9.787332340716923e-7",
            "extra": "mean: 10.73349999861269 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32795.59489555472,
            "unit": "iter/sec",
            "range": "stddev: 0.000008386157421576426",
            "extra": "mean: 30.491900000129135 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 107698.65915394184,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029900174391089234",
            "extra": "mean: 9.285166666472833 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 54315.158277358314,
            "unit": "iter/sec",
            "range": "stddev: 0.000004129426359814853",
            "extra": "mean: 18.411066665654136 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34799.029802105404,
            "unit": "iter/sec",
            "range": "stddev: 0.000006557609341420652",
            "extra": "mean: 28.73643333411261 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 95794.61633873207,
            "unit": "iter/sec",
            "range": "stddev: 0.000003880135839501455",
            "extra": "mean: 10.439000000417309 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 58523.110774605455,
            "unit": "iter/sec",
            "range": "stddev: 0.000002839571603469334",
            "extra": "mean: 17.08726666720395 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 48166.772636467285,
            "unit": "iter/sec",
            "range": "stddev: 0.0000041405356512342515",
            "extra": "mean: 20.761199998749664 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26092.56583821101,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028207791960814567",
            "extra": "mean: 38.32509252637621 usec\nrounds: 27149"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 130379.62635944539,
            "unit": "iter/sec",
            "range": "stddev: 0.000001332511363912797",
            "extra": "mean: 7.6699099999189 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 104511.73119822155,
            "unit": "iter/sec",
            "range": "stddev: 8.58312036208195e-7",
            "extra": "mean: 9.568303850056374 usec\nrounds: 108649"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "801bcf36ce08dbfaf1c58e99db3aed4632d58bdb",
          "message": "fix: record type-changing tracked attribute assignments (merges PR #86, addresses #59)\n\n(cherry picked from commit 992ee0f018098111e8d048d3bac03ec4e612abd4)\n\nCo-authored-by: Mayank Dhingra <mayankdhingra02@gmail.com>",
          "timestamp": "2026-11-05T11:19:10Z",
          "tree_id": "9a7726c76c5181010b1eeca57a3b8e940ad3f24e",
          "url": "https://github.com/endavis/pydatatracker/commit/801bcf36ce08dbfaf1c58e99db3aed4632d58bdb"
        },
        "date": 1793877604899,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 1115.535054692542,
            "unit": "iter/sec",
            "range": "stddev: 0.00002153441307892494",
            "extra": "mean: 896.4308165785206 usec\nrounds: 1134"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 331.4826141148731,
            "unit": "iter/sec",
            "range": "stddev: 0.000033525002590171765",
            "extra": "mean: 3.0167494686567684 msec\nrounds: 335"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 1114.714266594252,
            "unit": "iter/sec",
            "range": "stddev: 0.000008880213045912407",
            "extra": "mean: 897.0908778760546 usec\nrounds: 1130"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 1150.4752882053592,
            "unit": "iter/sec",
            "range": "stddev: 0.000020794624872508013",
            "extra": "mean: 869.2059796954983 usec\nrounds: 1182"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1142.4506139060438,
            "unit": "iter/sec",
            "range": "stddev: 0.000015893185975494297",
            "extra": "mean: 875.3113594827486 usec\nrounds: 1160"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 193888.63040849543,
            "unit": "iter/sec",
            "range": "stddev: 0.000001100365913964055",
            "extra": "mean: 5.1575999989950105 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 138468.99449169147,
            "unit": "iter/sec",
            "range": "stddev: 5.294526842207461e-7",
            "extra": "mean: 7.2218333329487905 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 54705.69249745919,
            "unit": "iter/sec",
            "range": "stddev: 0.000005339407325336018",
            "extra": "mean: 18.27963333151198 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 173781.07062347594,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025776224890196146",
            "extra": "mean: 5.754366666129347 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 126342.91997785238,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015596846395683156",
            "extra": "mean: 7.91496666513088 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 75081.83920367606,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023584018463753265",
            "extra": "mean: 13.318800000187519 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 149893.5755741872,
            "unit": "iter/sec",
            "range": "stddev: 0.000002926955410006033",
            "extra": "mean: 6.6713999994287105 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 105568.38017689218,
            "unit": "iter/sec",
            "range": "stddev: 0.000002228068046929493",
            "extra": "mean: 9.472533331707686 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 93024.12114667994,
            "unit": "iter/sec",
            "range": "stddev: 0.000002695281129885956",
            "extra": "mean: 10.749900000917023 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 38198.53737980372,
            "unit": "iter/sec",
            "range": "stddev: 0.00000455381824473654",
            "extra": "mean: 26.17901282599157 usec\nrounds: 39451"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 180042.30996070523,
            "unit": "iter/sec",
            "range": "stddev: 0.000001524727130017435",
            "extra": "mean: 5.554249999448757 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 146161.14308640984,
            "unit": "iter/sec",
            "range": "stddev: 5.867369710823365e-7",
            "extra": "mean: 6.841763678659822 usec\nrounds: 152208"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e1c9216de3c29ffd5c48f949120efddaf521b443",
          "message": "feat: serialize tracked container mutations with a tree-wide RLock (merges PR #87, addresses #65)\n\n* feat: serialize tracked container mutations with a tree-wide RLock\n\nConcurrent mutation of one container corrupted the per-call tracking\ncontext: changes were lost, actions mislabelled and threads died with\nKeyError('removed_items').\n\nEvery container tree now shares one threading.RLock, held for the whole\nof each mutating call (lock check, mutation, change entry, forwarding to\nparents, observer notification). A linked child adopts its root's lock\nwith all its descendants; an unlinked child gets a fresh one. Reads stay\nunlocked. copy/deepcopy/pickle drop the lock and give the copy its own.\n\nRecords the decision in ADR-0001 and documents the threading model and\nits caveats in docs/usage/threading.md.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\n* test: use per-thread unique values in the TrackedAttr stress test\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T11:56:09Z",
          "tree_id": "83cf85192d4e4143a9e70b5d5b28126536996c1e",
          "url": "https://github.com/endavis/pydatatracker/commit/e1c9216de3c29ffd5c48f949120efddaf521b443"
        },
        "date": 1793879827539,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 533.834330224252,
            "unit": "iter/sec",
            "range": "stddev: 0.000027346419787380582",
            "extra": "mean: 1.8732403357796832 msec\nrounds: 545"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 161.71181134382385,
            "unit": "iter/sec",
            "range": "stddev: 0.0000831413301032076",
            "extra": "mean: 6.183840201219738 msec\nrounds: 164"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 529.5922482699802,
            "unit": "iter/sec",
            "range": "stddev: 0.000043693059996393226",
            "extra": "mean: 1.8882451608132507 msec\nrounds: 541"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 545.827731675415,
            "unit": "iter/sec",
            "range": "stddev: 0.00012280248744860392",
            "extra": "mean: 1.832079870567415 msec\nrounds: 564"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 544.3588904235858,
            "unit": "iter/sec",
            "range": "stddev: 0.00008126665861371446",
            "extra": "mean: 1.8370233637993185 msec\nrounds: 558"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 87973.9597098519,
            "unit": "iter/sec",
            "range": "stddev: 5.851760127715232e-7",
            "extra": "mean: 11.366999999751215 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 60073.77059183524,
            "unit": "iter/sec",
            "range": "stddev: 0.000003668068667163798",
            "extra": "mean: 16.6461999995704 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 30105.97302447226,
            "unit": "iter/sec",
            "range": "stddev: 0.000011151691651259717",
            "extra": "mean: 33.216000000635404 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 61922.316394018875,
            "unit": "iter/sec",
            "range": "stddev: 0.000004277626991808027",
            "extra": "mean: 16.149266665621553 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 42447.88461165051,
            "unit": "iter/sec",
            "range": "stddev: 0.000004363817074027701",
            "extra": "mean: 23.5582999989011 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28675.890744882607,
            "unit": "iter/sec",
            "range": "stddev: 0.000008172760859034225",
            "extra": "mean: 34.872499999967964 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 58006.99564297346,
            "unit": "iter/sec",
            "range": "stddev: 0.000006021274932417942",
            "extra": "mean: 17.239300000208384 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 40989.26217833483,
            "unit": "iter/sec",
            "range": "stddev: 0.000005327508731149132",
            "extra": "mean: 24.396633334096883 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 26927.661530188856,
            "unit": "iter/sec",
            "range": "stddev: 0.000009452783898137883",
            "extra": "mean: 37.1365333331634 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17264.853440974515,
            "unit": "iter/sec",
            "range": "stddev: 0.000009663352209066366",
            "extra": "mean: 57.92114039188478 usec\nrounds: 18833"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 72243.03423466744,
            "unit": "iter/sec",
            "range": "stddev: 0.000004285584155546625",
            "extra": "mean: 13.84216500031954 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 67594.2640715852,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018123295581517744",
            "extra": "mean: 14.79415470728341 usec\nrounds: 69945"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b10f4d737725b50ff0ee44dcf43e6625f6a09dca",
          "message": "feat: give copies and pickles of tracked containers independent state (merges PR #90, addresses #66)\n\ncopy.deepcopy and pickle failed on trees with tracked children\n(cannot pickle 'WeakMethod'), pickle of a non-empty TrackedDict failed\nbecause items were replayed before the tracking state existed, and\ncopy.copy shared the change log, observers and uuid with the original.\nTrackedDict.copy() and TrackedList.copy() logged a change entry and\nraised on a locked container.\n\ncopy.copy, copy.deepcopy and pickle now share one restore path: the\nobject is rebuilt without calling __init__, keeps its data,\nconfiguration and lock state, and gets a new uuid, a fresh history (its\nown init entry), no observers and a fresh tree lock. deepcopy and pickle\ncopy tracked children and link them to the copy; copy.copy shares child\nobjects without linking them. copy() stays a deep, untracked snapshot\nbut is now a read: it records nothing and works when locked.\n\n_tracking_remove_child_tracked_item now ignores an item that is not a\nchild of this container instead of giving it a fresh tree lock.\n\nRecords the decision in ADR-0002 and documents copy semantics in\ndocs/usage/basics.md and docs/usage/threading.md.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T12:53:16Z",
          "tree_id": "050e285225be036cdf3c33513d50a8838f00c2ad",
          "url": "https://github.com/endavis/pydatatracker/commit/b10f4d737725b50ff0ee44dcf43e6625f6a09dca"
        },
        "date": 1793883260335,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 633.3723748113823,
            "unit": "iter/sec",
            "range": "stddev: 0.00011198459190583563",
            "extra": "mean: 1.5788500410959652 msec\nrounds: 657"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 207.66567275860808,
            "unit": "iter/sec",
            "range": "stddev: 0.00008946667561445624",
            "extra": "mean: 4.815432356807503 msec\nrounds: 213"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 648.4277704884234,
            "unit": "iter/sec",
            "range": "stddev: 0.00005195928706013067",
            "extra": "mean: 1.5421918145898614 msec\nrounds: 658"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 711.4261089030826,
            "unit": "iter/sec",
            "range": "stddev: 0.000029775162007276093",
            "extra": "mean: 1.4056273553719543 msec\nrounds: 726"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 706.3063427481432,
            "unit": "iter/sec",
            "range": "stddev: 0.00001841714560893371",
            "extra": "mean: 1.4158162534816467 msec\nrounds: 718"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 135354.01844633982,
            "unit": "iter/sec",
            "range": "stddev: 5.699741965287065e-7",
            "extra": "mean: 7.388033332726233 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 70572.12824294584,
            "unit": "iter/sec",
            "range": "stddev: 0.000003416150154821595",
            "extra": "mean: 14.169900000145693 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 34780.794044796414,
            "unit": "iter/sec",
            "range": "stddev: 0.000005226311191998093",
            "extra": "mean: 28.751500000604818 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 96038.72281633083,
            "unit": "iter/sec",
            "range": "stddev: 0.000003785399836167177",
            "extra": "mean: 10.412466666309683 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 51020.061086716654,
            "unit": "iter/sec",
            "range": "stddev: 0.0000072927148101697266",
            "extra": "mean: 19.600133333833963 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 42411.099268697646,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033862361463370267",
            "extra": "mean: 23.57873333262243 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 99778.15989667269,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027487007291973486",
            "extra": "mean: 10.022233332781147 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 52597.43675238722,
            "unit": "iter/sec",
            "range": "stddev: 0.0000046836131960116056",
            "extra": "mean: 19.01233333304238 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 42457.9772173039,
            "unit": "iter/sec",
            "range": "stddev: 0.000005277600794739438",
            "extra": "mean: 23.552699999858834 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 24118.66936082363,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022090158960651813",
            "extra": "mean: 41.46165715196201 usec\nrounds: 25014"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 115045.14371267406,
            "unit": "iter/sec",
            "range": "stddev: 0.00000187224161244844",
            "extra": "mean: 8.692240000129914 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 89972.09390989626,
            "unit": "iter/sec",
            "range": "stddev: 9.201246188577448e-7",
            "extra": "mean: 11.114557375995531 usec\nrounds: 92713"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b3006627401505a7ec10ed0043e44a6ecee94bec",
          "message": "feat: link already-tracked containers as children when stored (merges PR #89, addresses #67)\n\nOnly values a container converted itself were linked, so a TrackedDict or\nTrackedList built elsewhere and stored into another tracked container did\nnot forward its changes, inherit the lock state or join the tree lock.\n\nAny trackable value stored into a tracked container is now linked as a\nchild, whatever tracking_auto_convert is set to. A container may have\nseveral parents: each records the change with its own path. Linking two\ntrees merges them into one tree lock, permanently; a child unlinked from\nits last parent gets a fresh lock. A child is locked if any parent locks\nit. A value that would close a cycle is stored but not linked. An\nobserver that links two trees its thread already holds raises\nRuntimeError.\n\nRecords the design in ADR-0002 (amending ADR-0001) and documents the\nbehavior in docs/usage/basics.md and docs/usage/threading.md.\n\nBREAKING CHANGE: storing an already-tracked container links it as a child:\nits changes are forwarded to the new parent, it takes the parent's lock\nstate (locked if any parent is locked) and its tree merges into the\nparent's thread lock. To keep a container independent of the parent,\nstore x.copy() (a plain, untracked snapshot) or another plain value.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T14:05:51Z",
          "tree_id": "74c6d0a24eb8009978942883aedbe8fb68be518f",
          "url": "https://github.com/endavis/pydatatracker/commit/b3006627401505a7ec10ed0043e44a6ecee94bec"
        },
        "date": 1793887613565,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 591.818837449399,
            "unit": "iter/sec",
            "range": "stddev: 0.00004875904140040149",
            "extra": "mean: 1.6897062694215117 msec\nrounds: 605"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 204.35647306117573,
            "unit": "iter/sec",
            "range": "stddev: 0.00007953231918560561",
            "extra": "mean: 4.893409956731061 msec\nrounds: 208"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 581.0444144271079,
            "unit": "iter/sec",
            "range": "stddev: 0.00009321458535971593",
            "extra": "mean: 1.7210388314049443 msec\nrounds: 605"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 614.1070268260129,
            "unit": "iter/sec",
            "range": "stddev: 0.00003132807424697145",
            "extra": "mean: 1.6283806507938188 msec\nrounds: 630"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 603.6834311233979,
            "unit": "iter/sec",
            "range": "stddev: 0.00008882426369150388",
            "extra": "mean: 1.6564973435482475 msec\nrounds: 620"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 116105.36174617942,
            "unit": "iter/sec",
            "range": "stddev: 5.577722144150997e-7",
            "extra": "mean: 8.612866666624086 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 63013.56052020919,
            "unit": "iter/sec",
            "range": "stddev: 0.000002340621233725404",
            "extra": "mean: 15.86959999949992 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 23770.152136751305,
            "unit": "iter/sec",
            "range": "stddev: 0.00001246176689396965",
            "extra": "mean: 42.06956666692463 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 85061.499464262,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031253008946568093",
            "extra": "mean: 11.756199999979344 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 45583.630006191735,
            "unit": "iter/sec",
            "range": "stddev: 0.000004687605963289497",
            "extra": "mean: 21.937700000288867 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 25215.338994524747,
            "unit": "iter/sec",
            "range": "stddev: 0.000009526275607004204",
            "extra": "mean: 39.65840000077492 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 90562.21019809008,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037018836458431137",
            "extra": "mean: 11.04213333367928 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 48909.162642737836,
            "unit": "iter/sec",
            "range": "stddev: 0.000004218203841841462",
            "extra": "mean: 20.446066666579554 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 23880.939189656197,
            "unit": "iter/sec",
            "range": "stddev: 0.00001150678088427347",
            "extra": "mean: 41.87439999986017 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 21650.81700435011,
            "unit": "iter/sec",
            "range": "stddev: 0.00000248232668762897",
            "extra": "mean: 46.18763346432048 usec\nrounds: 22388"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 102424.0180215363,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021148083662163654",
            "extra": "mean: 9.763335000094742 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 70565.36659916764,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011302821604656077",
            "extra": "mean: 14.171257774090494 usec\nrounds: 73417"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a7c906b6f008567ba08842bc87e1f39a6ef27589",
          "message": "refactor: acquire the tree lock once per mutating call (merges PR #91, addresses #88)\n\nA `@check_lock @track_changes` method took the tree lock three times:\nonce in check_lock, again in track_changes, and again in\ntracking_create_change. TrackedAttr assignment took it twice.\n\n- tracking_create_change is now a locking wrapper around\n  _tracking_create_change_locked, which internal paths call when they\n  already hold the lock.\n- The body of track_changes moved into _run_tracked. track_changes\n  registers that lock-free body in _UNLOCKED_BODIES, and check_lock runs\n  it under the lock it already holds. track_changes still locks when it\n  is used on its own, and no decorator stack changed.\n- The lock/unlock and TrackedAttr paths that hold the lock call the\n  locked body.\n\nEach common mutation now takes the lock exactly once. That includes\nsetitem, pop, append, TrackedAttr assignment, and a nested setitem\nforwarded to a parent. tests/test_lock_acquisitions.py checks this with\na counting lock.\n\nAddresses #88\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T14:25:15Z",
          "tree_id": "48b023b3902d1a2a8527ad639ed3a0de1141f8e8",
          "url": "https://github.com/endavis/pydatatracker/commit/a7c906b6f008567ba08842bc87e1f39a6ef27589"
        },
        "date": 1793888773076,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 464.6698910530474,
            "unit": "iter/sec",
            "range": "stddev: 0.00025795626665380873",
            "extra": "mean: 2.1520654108527952 msec\nrounds: 516"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 158.94857238367297,
            "unit": "iter/sec",
            "range": "stddev: 0.00006972237495544532",
            "extra": "mean: 6.291343074074184 msec\nrounds: 162"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 508.97468110120593,
            "unit": "iter/sec",
            "range": "stddev: 0.00003946545141259977",
            "extra": "mean: 1.9647342729041513 msec\nrounds: 513"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 523.4888016664678,
            "unit": "iter/sec",
            "range": "stddev: 0.000030467648897234344",
            "extra": "mean: 1.9102605381750524 msec\nrounds: 537"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 504.9800144166185,
            "unit": "iter/sec",
            "range": "stddev: 0.00016228684585586168",
            "extra": "mean: 1.9802763900572513 msec\nrounds: 523"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 76377.2731725472,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017002744877339724",
            "extra": "mean: 13.092900001036394 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 53240.29296420661,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029228223458286128",
            "extra": "mean: 18.782766666447515 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 22127.581736115808,
            "unit": "iter/sec",
            "range": "stddev: 0.000011169611504554932",
            "extra": "mean: 45.192466665611164 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 58902.18114912155,
            "unit": "iter/sec",
            "range": "stddev: 0.000003695450232926121",
            "extra": "mean: 16.97729999960984 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 30042.87117726494,
            "unit": "iter/sec",
            "range": "stddev: 0.000007119896979931244",
            "extra": "mean: 33.28576666656128 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 15696.533682268942,
            "unit": "iter/sec",
            "range": "stddev: 0.000009596784193901126",
            "extra": "mean: 63.708333332831074 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 59933.35410953994,
            "unit": "iter/sec",
            "range": "stddev: 0.000004762816064016142",
            "extra": "mean: 16.685200000191948 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 27410.978279267725,
            "unit": "iter/sec",
            "range": "stddev: 0.0000059046928793475635",
            "extra": "mean: 36.481733333696795 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 15392.24046368907,
            "unit": "iter/sec",
            "range": "stddev: 0.000008529962635947564",
            "extra": "mean: 64.96780000020408 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 14969.381637059494,
            "unit": "iter/sec",
            "range": "stddev: 0.000006095865577453245",
            "extra": "mean: 66.80302662097368 usec\nrounds: 16040"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 65818.68072538322,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025212408109401732",
            "extra": "mean: 15.193254999630312 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 52013.04099078696,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020774204394428262",
            "extra": "mean: 19.225947588358263 usec\nrounds: 54568"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d44b0760f724868bd0726056fe5e13d21c9fcd2f",
          "message": "fix: raise KeyError from TrackedDict.pop on a missing key (merges PR #92, addresses #51)\n\nfix: raise KeyError from TrackedDict.pop on a missing key without a default\n\npop(missing) returned None and logged an update entry. Use a private\n_MISSING sentinel default so dict.pop raises, as the builtin does, and\nno change entry is recorded.\n\nBREAKING CHANGE: TrackedDict.pop(missing_key) now raises KeyError like\ndict.pop instead of returning None. Pass a default, pop(key, None), to\nkeep the old result.\n\nAddresses #51\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T14:46:20Z",
          "tree_id": "26457e1da4ffaead48a5585d794184475084349e",
          "url": "https://github.com/endavis/pydatatracker/commit/d44b0760f724868bd0726056fe5e13d21c9fcd2f"
        },
        "date": 1793890041087,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 688.1739522690963,
            "unit": "iter/sec",
            "range": "stddev: 0.0001100930422950318",
            "extra": "mean: 1.4531209684742188 msec\nrounds: 793"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 265.40922400225526,
            "unit": "iter/sec",
            "range": "stddev: 0.0001247477280021294",
            "extra": "mean: 3.7677665641021685 msec\nrounds: 273"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 766.4943470943998,
            "unit": "iter/sec",
            "range": "stddev: 0.00003053846424134714",
            "extra": "mean: 1.3046410632912888 msec\nrounds: 790"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 779.0086022411845,
            "unit": "iter/sec",
            "range": "stddev: 0.000022474870129410593",
            "extra": "mean: 1.2836828722083813 msec\nrounds: 806"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 772.3728584180267,
            "unit": "iter/sec",
            "range": "stddev: 0.000018275793646701144",
            "extra": "mean: 1.2947114714105814 msec\nrounds: 787"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 134423.05623057505,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011666717582966693",
            "extra": "mean: 7.4392000006658545 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 71019.02836145721,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032472598836844955",
            "extra": "mean: 14.080733334035738 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 27879.6676370445,
            "unit": "iter/sec",
            "range": "stddev: 0.00000649743008433618",
            "extra": "mean: 35.86843333351908 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 109639.50532004239,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028269904240253214",
            "extra": "mean: 9.120799998877754 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 49592.59681906954,
            "unit": "iter/sec",
            "range": "stddev: 0.000010198816027250092",
            "extra": "mean: 20.164299999218354 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 36210.23663388009,
            "unit": "iter/sec",
            "range": "stddev: 0.000003038215070039881",
            "extra": "mean: 27.61650000001244 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 108895.68882662916,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032990674686343604",
            "extra": "mean: 9.18309999941395 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 71944.34385534796,
            "unit": "iter/sec",
            "range": "stddev: 0.000002341208800935568",
            "extra": "mean: 13.899633333380734 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 42277.220188183244,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019368022450243435",
            "extra": "mean: 23.65340000001955 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 24450.523857292428,
            "unit": "iter/sec",
            "range": "stddev: 0.000004932229463663029",
            "extra": "mean: 40.898919214843225 usec\nrounds: 28223"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 106749.33334844894,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021725463444725054",
            "extra": "mean: 9.367740000172375 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 89242.77976773972,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011532286452416217",
            "extra": "mean: 11.205388296986788 usec\nrounds: 97428"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9dc7e81b760020f2c0cd963103923be438727f93",
          "message": "fix: do not log no-op operations on tracked containers (merges PR #94, addresses #62)\n\nfix: do not log no-op operations on tracked containers (addresses #62)\n\npop(missing, default), setdefault on an existing key, clear() on an empty\ndict or list, and sort()/reverse() that leave the order unchanged no longer\nrecord a change entry.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T14:50:20Z",
          "tree_id": "dc110004db8fb19e94a1e7453662d3a797bdb1d4",
          "url": "https://github.com/endavis/pydatatracker/commit/9dc7e81b760020f2c0cd963103923be438727f93"
        },
        "date": 1793890283873,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 507.75992585802163,
            "unit": "iter/sec",
            "range": "stddev: 0.000040100032132226464",
            "extra": "mean: 1.9694346660189508 msec\nrounds: 515"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 160.3564051948394,
            "unit": "iter/sec",
            "range": "stddev: 0.0000637271665114412",
            "extra": "mean: 6.236108865030745 msec\nrounds: 163"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 504.993412267482,
            "unit": "iter/sec",
            "range": "stddev: 0.000024490994173631424",
            "extra": "mean: 1.9802238518516075 msec\nrounds: 513"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 535.7945924054535,
            "unit": "iter/sec",
            "range": "stddev: 0.00002066001220251817",
            "extra": "mean: 1.8663868844037659 msec\nrounds: 545"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 522.7211554086755,
            "unit": "iter/sec",
            "range": "stddev: 0.000024942532003272418",
            "extra": "mean: 1.9130658662899858 msec\nrounds: 531"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 81655.9833300284,
            "unit": "iter/sec",
            "range": "stddev: 5.443689637995935e-7",
            "extra": "mean: 12.246500001822369 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 59146.51578076972,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023467817882020865",
            "extra": "mean: 16.907166665684294 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 39044.65537209828,
            "unit": "iter/sec",
            "range": "stddev: 0.000005122532065675071",
            "extra": "mean: 25.6117000001647 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 59047.214153852336,
            "unit": "iter/sec",
            "range": "stddev: 0.000003929424331122735",
            "extra": "mean: 16.935599999593855 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 40004.2137775317,
            "unit": "iter/sec",
            "range": "stddev: 0.000003769125789015131",
            "extra": "mean: 24.99736666644973 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34153.19986907915,
            "unit": "iter/sec",
            "range": "stddev: 0.00000517253552268188",
            "extra": "mean: 29.27983333430954 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 63100.10832394179,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033626894016756854",
            "extra": "mean: 15.847833332808628 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 46729.117532645825,
            "unit": "iter/sec",
            "range": "stddev: 0.000004118140256712543",
            "extra": "mean: 21.399933334957193 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 40119.39531913446,
            "unit": "iter/sec",
            "range": "stddev: 0.000004435121400794753",
            "extra": "mean: 24.92560000083207 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 15190.600418462041,
            "unit": "iter/sec",
            "range": "stddev: 0.0000064998738311562435",
            "extra": "mean: 65.83018264272428 usec\nrounds: 16097"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 67377.97596181309,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027222700455126174",
            "extra": "mean: 14.841644999350478 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 53308.48691160377,
            "unit": "iter/sec",
            "range": "stddev: 0.000001615839351442242",
            "extra": "mean: 18.758739141446686 usec\nrounds: 55118"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ac248989d0c8e8c56ed12e1e12d22d788588efa5",
          "message": "fix: log the stored values from TrackedList.extend (merges PR #95, addresses #61)\n\nfix: log stored values in TrackedList.extend\n\nextend logged the argument, so a generator was recorded as an exhausted\ngenerator object. Materialize the iterable once and log the stored\n(converted) list. This also lets a locked list take a generator.\n\nAddresses #61\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T15:06:47Z",
          "tree_id": "b3fc6641e3db1a0d40f5fc19f7e4cff84cebb911",
          "url": "https://github.com/endavis/pydatatracker/commit/ac248989d0c8e8c56ed12e1e12d22d788588efa5"
        },
        "date": 1793891267381,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 640.8813768869501,
            "unit": "iter/sec",
            "range": "stddev: 0.00016254128483118868",
            "extra": "mean: 1.5603511602372517 msec\nrounds: 674"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 195.28511082951698,
            "unit": "iter/sec",
            "range": "stddev: 0.000031152884553311494",
            "extra": "mean: 5.120718091370496 msec\nrounds: 197"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 663.3384031893813,
            "unit": "iter/sec",
            "range": "stddev: 0.000023989950057410107",
            "extra": "mean: 1.5075261664211272 msec\nrounds: 679"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 686.3826402923692,
            "unit": "iter/sec",
            "range": "stddev: 0.000018150993370437154",
            "extra": "mean: 1.456913303597019 msec\nrounds: 695"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 673.4502987063033,
            "unit": "iter/sec",
            "range": "stddev: 0.00002320316995649306",
            "extra": "mean: 1.4848905730994522 msec\nrounds: 684"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 129020.60459792278,
            "unit": "iter/sec",
            "range": "stddev: 6.384589824930322e-7",
            "extra": "mean: 7.75069999955728 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 83873.15025156233,
            "unit": "iter/sec",
            "range": "stddev: 8.604382872068157e-7",
            "extra": "mean: 11.92276666609852 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35235.04712685646,
            "unit": "iter/sec",
            "range": "stddev: 0.000005616020122036143",
            "extra": "mean: 28.380833333348697 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 85657.26244952255,
            "unit": "iter/sec",
            "range": "stddev: 0.000003644668724985882",
            "extra": "mean: 11.674433333534276 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 47885.68728606195,
            "unit": "iter/sec",
            "range": "stddev: 0.000011375508324608914",
            "extra": "mean: 20.88306666720996 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 33759.79455923163,
            "unit": "iter/sec",
            "range": "stddev: 0.000005005106947190293",
            "extra": "mean: 29.62103333435569 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 98045.94432148681,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026919997709209997",
            "extra": "mean: 10.19930000083491 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 51669.528585994856,
            "unit": "iter/sec",
            "range": "stddev: 0.000005017336508304584",
            "extra": "mean: 19.353766666085903 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 41887.03903352863,
            "unit": "iter/sec",
            "range": "stddev: 0.000005411431565829011",
            "extra": "mean: 23.873733333109232 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 22299.643882237702,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022856112007655507",
            "extra": "mean: 44.84376545566849 usec\nrounds: 23066"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 108794.63163950328,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014563642766318226",
            "extra": "mean: 9.19162999984735 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 71755.73087589855,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011309195166497523",
            "extra": "mean: 13.936169108631878 usec\nrounds: 75076"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bc3b45a116d3d5aed5f34097a613db0864701cc2",
          "message": "fix: show the most recent 20 changes in tracking_get_formatted_updates (merges PR #96, addresses #57)\n\nIt took the oldest 20 entries via islice; use tracking_changes(most_recent=20)\nso the newest 20 are shown, still in chronological order.\n\nAddresses #57\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T15:11:08Z",
          "tree_id": "a7e34559ef5d8eb74b213f3516031eefa4fea14a",
          "url": "https://github.com/endavis/pydatatracker/commit/bc3b45a116d3d5aed5f34097a613db0864701cc2"
        },
        "date": 1793891802917,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 670.4652341200174,
            "unit": "iter/sec",
            "range": "stddev: 0.00005442020235408416",
            "extra": "mean: 1.4915016455886716 msec\nrounds: 680"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 211.43228964173858,
            "unit": "iter/sec",
            "range": "stddev: 0.00003626552930895694",
            "extra": "mean: 4.729646553487408 msec\nrounds: 215"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 666.7549766348509,
            "unit": "iter/sec",
            "range": "stddev: 0.000018538170106441724",
            "extra": "mean: 1.499801328888545 msec\nrounds: 675"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 699.0761677877446,
            "unit": "iter/sec",
            "range": "stddev: 0.00002218956289090825",
            "extra": "mean: 1.430459291960333 msec\nrounds: 709"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 684.9634902632648,
            "unit": "iter/sec",
            "range": "stddev: 0.000014574169627386859",
            "extra": "mean: 1.4599318273382005 msec\nrounds: 695"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 125589.22279030117,
            "unit": "iter/sec",
            "range": "stddev: 6.587236791317132e-7",
            "extra": "mean: 7.96246666538991 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 84572.5562272693,
            "unit": "iter/sec",
            "range": "stddev: 9.874647791566667e-7",
            "extra": "mean: 11.824166663624663 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 38098.09242576459,
            "unit": "iter/sec",
            "range": "stddev: 0.000005178224684683538",
            "extra": "mean: 26.24803333522626 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 97315.39267364121,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033430045097078927",
            "extra": "mean: 10.27586666945505 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 52390.12480843055,
            "unit": "iter/sec",
            "range": "stddev: 0.000003239428383102955",
            "extra": "mean: 19.087566667508327 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 35179.515202617826,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037643721384814945",
            "extra": "mean: 28.425633333502752 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 101030.8514512996,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027600934092112887",
            "extra": "mean: 9.897966666964445 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 59903.79449651556,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027310398495713134",
            "extra": "mean: 16.693433335982867 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 45096.167575884894,
            "unit": "iter/sec",
            "range": "stddev: 0.000006030018669917952",
            "extra": "mean: 22.174833334058043 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 22408.349363285506,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020830311332010983",
            "extra": "mean: 44.62622318975574 usec\nrounds: 23200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 108583.23312387809,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016429626739983569",
            "extra": "mean: 9.209524999675978 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 72461.28912382173,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010604786027741857",
            "extra": "mean: 13.800472115410502 usec\nrounds: 74683"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2d5e204dbd58701ecbb22b08bc41c05faf654a2d",
          "message": "fix: accept naive datetimes in changes_since (merges PR #97, addresses #58)\n\nfix: accept naive datetimes in changes_since (addresses #58)\n\nA naive datetime is interpreted as local time via astimezone(), so it no\nlonger raises TypeError against tz-aware entry timestamps. _tracking_created\nis now timezone-aware, matching the change-log timestamps.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T15:16:10Z",
          "tree_id": "5e2cf039737146f92175ca96f68a75c7cb018e6e",
          "url": "https://github.com/endavis/pydatatracker/commit/2d5e204dbd58701ecbb22b08bc41c05faf654a2d"
        },
        "date": 1793891838411,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 513.73873069528,
            "unit": "iter/sec",
            "range": "stddev: 0.000032115353554371564",
            "extra": "mean: 1.9465147170170085 msec\nrounds: 523"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 158.65183465155337,
            "unit": "iter/sec",
            "range": "stddev: 0.00006525158519125368",
            "extra": "mean: 6.303110217390789 msec\nrounds: 161"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 512.887282894485,
            "unit": "iter/sec",
            "range": "stddev: 0.00003063208121639116",
            "extra": "mean: 1.9497461398467302 msec\nrounds: 522"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 539.3778655650897,
            "unit": "iter/sec",
            "range": "stddev: 0.00002170360299121657",
            "extra": "mean: 1.853987832727119 msec\nrounds: 550"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 530.113683896637,
            "unit": "iter/sec",
            "range": "stddev: 0.000033256517167199",
            "extra": "mean: 1.8863878265685041 msec\nrounds: 542"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 78317.53058651651,
            "unit": "iter/sec",
            "range": "stddev: 4.89146881586902e-7",
            "extra": "mean: 12.768533334887403 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 58815.11077651375,
            "unit": "iter/sec",
            "range": "stddev: 0.000002294033109019339",
            "extra": "mean: 17.00243333383848 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 38819.97624360966,
            "unit": "iter/sec",
            "range": "stddev: 0.000004133787942466149",
            "extra": "mean: 25.759933332381024 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 57015.14322269657,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031919214563066727",
            "extra": "mean: 17.53919999979795 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 36885.12496647118,
            "unit": "iter/sec",
            "range": "stddev: 0.000004280968513837242",
            "extra": "mean: 27.111200000244178 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28554.2416381357,
            "unit": "iter/sec",
            "range": "stddev: 0.000003944990013493677",
            "extra": "mean: 35.02106666578205 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 57286.017627126625,
            "unit": "iter/sec",
            "range": "stddev: 0.000006019643053071575",
            "extra": "mean: 17.456266667181808 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 42815.367293050804,
            "unit": "iter/sec",
            "range": "stddev: 0.000003258321477677343",
            "extra": "mean: 23.356099999224018 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 36628.694921399954,
            "unit": "iter/sec",
            "range": "stddev: 0.000005292055693173875",
            "extra": "mean: 27.300999998658426 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 15291.175381540148,
            "unit": "iter/sec",
            "range": "stddev: 0.000005720379469573726",
            "extra": "mean: 65.39719642528085 usec\nrounds: 16393"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 67844.88353261609,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025271965095368246",
            "extra": "mean: 14.739504999212727 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 53016.88140761157,
            "unit": "iter/sec",
            "range": "stddev: 0.000002001886107433186",
            "extra": "mean: 18.861916684832227 usec\nrounds: 55176"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "edaa3331a93f0ad922ee1a8bcd67ffbfda5c8c6e",
          "message": "fix: auto-convert only exact dict and list values (merges PR #98, addresses #60)\n\n_tracking_convert_to_trackable converted any isinstance(obj, dict/list)\nvalue. That flattened defaultdict, OrderedDict, Counter and user\nsubclasses into a plain TrackedDict or TrackedList, which lost their\nbehaviour. For example, a defaultdict stopped creating missing keys.\n\nAuto-convert now converts only values whose type is exactly dict or\nlist. A subclass instance is stored as it is: it keeps its type and\nbehaviour, and its contents are not tracked. Replacing the value is\nstill recorded. docs/usage/basics.md documents the rule and points to\nthe _tracking_convert_item hook for converting your own types.\n\nBREAKING CHANGE: with tracking_auto_convert=True, dict and list\nsubclasses (defaultdict, OrderedDict, Counter, user subclasses) are no\nlonger converted to TrackedDict or TrackedList. They are stored\nunchanged. To keep converting a type, override _tracking_convert_item\nand return a TrackedDict or TrackedList for it.\n\nAddresses #60\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T15:33:44Z",
          "tree_id": "6011184a107645c78774c743cb96df01386e8c07",
          "url": "https://github.com/endavis/pydatatracker/commit/edaa3331a93f0ad922ee1a8bcd67ffbfda5c8c6e"
        },
        "date": 1793892896639,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 507.41363803586404,
            "unit": "iter/sec",
            "range": "stddev: 0.000026465562643787567",
            "extra": "mean: 1.9707787198445779 msec\nrounds: 514"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 159.33807517151257,
            "unit": "iter/sec",
            "range": "stddev: 0.00006263628258727534",
            "extra": "mean: 6.275963851851438 msec\nrounds: 162"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 500.33530576385334,
            "unit": "iter/sec",
            "range": "stddev: 0.00015902370451121382",
            "extra": "mean: 1.9986596757814583 msec\nrounds: 512"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 531.1960164391072,
            "unit": "iter/sec",
            "range": "stddev: 0.000022306674600936418",
            "extra": "mean: 1.8825442380075401 msec\nrounds: 542"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 517.6184741738565,
            "unit": "iter/sec",
            "range": "stddev: 0.00003321956433636251",
            "extra": "mean: 1.9319248633775044 msec\nrounds: 527"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 75583.50466147791,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026439814756231887",
            "extra": "mean: 13.230399999031306 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 61776.82503609237,
            "unit": "iter/sec",
            "range": "stddev: 8.941787273218089e-7",
            "extra": "mean: 16.18730000150966 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 33829.49932273369,
            "unit": "iter/sec",
            "range": "stddev: 0.000005775042653486892",
            "extra": "mean: 29.560000000590968 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 56050.25091856944,
            "unit": "iter/sec",
            "range": "stddev: 0.000004647874989649336",
            "extra": "mean: 17.841133333244365 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 42372.46242000341,
            "unit": "iter/sec",
            "range": "stddev: 0.00000400674193806789",
            "extra": "mean: 23.60023333286184 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 29276.00441180211,
            "unit": "iter/sec",
            "range": "stddev: 0.000005978554919173311",
            "extra": "mean: 34.15766666563513 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 60413.3481278914,
            "unit": "iter/sec",
            "range": "stddev: 0.000003783776680029914",
            "extra": "mean: 16.552633333333233 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 47483.455969027935,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026505583469894526",
            "extra": "mean: 21.059966668227993 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 37767.868611932165,
            "unit": "iter/sec",
            "range": "stddev: 0.000004695368090307791",
            "extra": "mean: 26.47753333064884 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 15220.585433234814,
            "unit": "iter/sec",
            "range": "stddev: 0.0000053338041663774105",
            "extra": "mean: 65.70049518702851 usec\nrounds: 16206"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 66503.55561186273,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030581054969387688",
            "extra": "mean: 15.036790000166889 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 51885.966165011036,
            "unit": "iter/sec",
            "range": "stddev: 0.000003884186522990787",
            "extra": "mean: 19.27303419232354 usec\nrounds: 55451"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f5d7a6fd3d5053eedd6ff66b2d82db8360b086b9",
          "message": "feat: unify the tracked containers' constructor options (merges PR #99, addresses #69)\n\nTrackedDict, TrackedList and TrackedAttr now take the same keyword-only\ntracking options with the same defaults. TrackBase.__init__ no longer\nhas **kwargs, so an unknown option raises TypeError.\n\nOptions:\n- tracking_name, tracking_auto_convert, tracking_parent and\n  tracking_location.\n- tracking_capture_snapshots, tracking_capture_stack,\n  tracking_record_init and tracking_max_changes. For these, None\n  inherits the parent's value, or else the default.\n- tracking_auto_convert defaults to False on all three types.\n\nOther changes:\n- TrackedDict keeps keyword data (TrackedDict(a=1)). A tracking_* keyword\n  that is not an option now raises TypeError instead of silently becoming\n  data.\n- New read-only properties tracking_name and tracking_created.\n  TrackedAttr._tracking_get_original_value is now the public\n  tracking_get_original_value.\n- The internal tracking_auto_converted_in parameter and attribute are\n  removed.\n- Fixed: a TrackedAttr child stored None for the capture settings\n  instead of inheriting them from its parent.\n\nADR-0004 records the decision. docs/usage/basics.md documents the\noption set under \"Constructor options\".\n\nBREAKING CHANGE: the tracking options are keyword-only on all three\ncontainers, and an unknown option raises TypeError. TrackedAttr's\ntracking_auto_convert now defaults to False; pass\ntracking_auto_convert=True to keep converting. tracking_auto_converted_in\nis removed. TrackedDict rejects tracking_* keyword data; pass such keys\nin a mapping, TrackedDict({\"tracking_x\": 1}).\n_tracking_get_original_value is renamed tracking_get_original_value.\n\nAddresses #69\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T15:50:34Z",
          "tree_id": "d48f2e101cdce9220cfd899647a583a887028973",
          "url": "https://github.com/endavis/pydatatracker/commit/f5d7a6fd3d5053eedd6ff66b2d82db8360b086b9"
        },
        "date": 1793893891830,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 498.321629516566,
            "unit": "iter/sec",
            "range": "stddev: 0.00003498265226541514",
            "extra": "mean: 2.006736093253918 msec\nrounds: 504"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 155.67254572553597,
            "unit": "iter/sec",
            "range": "stddev: 0.00007787294482877528",
            "extra": "mean: 6.423740264150916 msec\nrounds: 159"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 495.33950268842614,
            "unit": "iter/sec",
            "range": "stddev: 0.00003796316164212611",
            "extra": "mean: 2.0188173860000234 msec\nrounds: 500"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 525.0471403675222,
            "unit": "iter/sec",
            "range": "stddev: 0.000043268379842599716",
            "extra": "mean: 1.904590889305712 msec\nrounds: 533"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 514.4941455320549,
            "unit": "iter/sec",
            "range": "stddev: 0.00003664980592997293",
            "extra": "mean: 1.943656713461468 msec\nrounds: 520"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 78091.8516345189,
            "unit": "iter/sec",
            "range": "stddev: 5.662634742766118e-7",
            "extra": "mean: 12.805433333558844 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 59265.815082369576,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011252314016159949",
            "extra": "mean: 16.87313333344302 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31239.489213260065,
            "unit": "iter/sec",
            "range": "stddev: 0.000006875444971606064",
            "extra": "mean: 32.01076666693818 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 54089.04138122751,
            "unit": "iter/sec",
            "range": "stddev: 0.000005521361828251665",
            "extra": "mean: 18.48803333288629 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 37951.48029768848,
            "unit": "iter/sec",
            "range": "stddev: 0.000004829374490862308",
            "extra": "mean: 26.34943333319484 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 27098.067907636447,
            "unit": "iter/sec",
            "range": "stddev: 0.000006433573361831943",
            "extra": "mean: 36.903000000165775 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 60897.75469978148,
            "unit": "iter/sec",
            "range": "stddev: 0.000003213731738519028",
            "extra": "mean: 16.420966666667407 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 41461.77638769792,
            "unit": "iter/sec",
            "range": "stddev: 0.0000044626189821387015",
            "extra": "mean: 24.11860000037791 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 29292.298078423766,
            "unit": "iter/sec",
            "range": "stddev: 0.000008548620103643373",
            "extra": "mean: 34.138666666668385 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 15850.715888174738,
            "unit": "iter/sec",
            "range": "stddev: 0.000005570180995231701",
            "extra": "mean: 63.088633160476974 usec\nrounds: 16773"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 70328.48324562935,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025386822462732225",
            "extra": "mean: 14.218990000216536 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 59161.3264784507,
            "unit": "iter/sec",
            "range": "stddev: 0.000001964682332368108",
            "extra": "mean: 16.90293405379013 usec\nrounds: 61535"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f9f4586d742ae302906558425f4fffe568499fe5",
          "message": "refactor: move duplicated notify, tree and uuid-tree logic into TrackBase (merges PR #100, addresses #70)\n\nTrackedDict, TrackedList and TrackedAttr each carried near-copies of the\nsame internals. These now live once on TrackBase:\n- Re-homing a child's change entry happens in\n  TrackBase._tracking_notify_observers, in the same order as before:\n  re-home, record, then the observer loop. The three overrides are gone.\n- One _tracking_format_tree_location serves all three types. It branches\n  on a _tracking_subscript_locations class flag, which dict and list set.\n- _tracking_known_uuids_tree and its helper moved to TrackBase. Each\n  type now supplies only a _tracking_tree_children hook.\n- TrackBase no longer imports its own subclasses to classify an object.\n  A _tracking_kind class attribute replaces _trackable_classes and\n  _load_trackable_classes.\n\nBehaviour is unchanged, and every existing test passes without edits.\ntests/test_trackbase_dedupe.py pins the re-homed entries, tree\nlocations and uuid-tree strings. It was written against the unmodified\nsource before the refactor.\n\nNotes:\n- #69 already covered the issue's __init__ bullet.\n- #56 is deliberately left alone. TrackedList's tree hook keeps the\n  self.index lookup, so after this change the #56 fix is a one-method\n  edit.\n- TrackedAttr._tracking_known_uuids_tree's private parameters are now\n  ordered (level, emptybar, attribute_name), to satisfy mypy's override\n  check. Every caller passes them by keyword.\n\nAddresses #70\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T16:12:28Z",
          "tree_id": "5037f8f0402fe9b0093c592d208ed60b4c2e87fa",
          "url": "https://github.com/endavis/pydatatracker/commit/f9f4586d742ae302906558425f4fffe568499fe5"
        },
        "date": 1793895223221,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 512.7863631958326,
            "unit": "iter/sec",
            "range": "stddev: 0.00010668354870478069",
            "extra": "mean: 1.9501298625956265 msec\nrounds: 524"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 160.1154116602283,
            "unit": "iter/sec",
            "range": "stddev: 0.00012980345425537936",
            "extra": "mean: 6.245494981595166 msec\nrounds: 163"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 514.702240806055,
            "unit": "iter/sec",
            "range": "stddev: 0.000036541945804334816",
            "extra": "mean: 1.9428708886791306 msec\nrounds: 530"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 539.4597454961469,
            "unit": "iter/sec",
            "range": "stddev: 0.00009862737070894427",
            "extra": "mean: 1.853706431941997 msec\nrounds: 551"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 536.0835383401622,
            "unit": "iter/sec",
            "range": "stddev: 0.00003142979805466956",
            "extra": "mean: 1.8653809126395293 msec\nrounds: 538"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 80040.34033296682,
            "unit": "iter/sec",
            "range": "stddev: 0.000001142335935340041",
            "extra": "mean: 12.493699999775268 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 62363.4500318035,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010752503944142327",
            "extra": "mean: 16.035033332665687 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 34932.87066619569,
            "unit": "iter/sec",
            "range": "stddev: 0.000005608298797817934",
            "extra": "mean: 28.62633333388468 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 58118.922939894685,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037037604041906273",
            "extra": "mean: 17.206100000066726 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 41166.60674718301,
            "unit": "iter/sec",
            "range": "stddev: 0.000004134015587583653",
            "extra": "mean: 24.291533332861565 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34534.56045992181,
            "unit": "iter/sec",
            "range": "stddev: 0.000004833685647918545",
            "extra": "mean: 28.956500001224107 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 60107.953882714086,
            "unit": "iter/sec",
            "range": "stddev: 0.000004061120492164241",
            "extra": "mean: 16.63673333401524 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 45330.915683794075,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034632398929768645",
            "extra": "mean: 22.06000000034199 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 27562.02834520561,
            "unit": "iter/sec",
            "range": "stddev: 0.000007435536065984018",
            "extra": "mean: 36.281799999452836 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16324.75846134424,
            "unit": "iter/sec",
            "range": "stddev: 0.00000498367246795411",
            "extra": "mean: 61.25664905658006 usec\nrounds: 17225"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 72481.46830312198,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020373210712459956",
            "extra": "mean: 13.796629999518473 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 59386.772883001846,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016450206838913955",
            "extra": "mean: 16.838766470272844 usec\nrounds: 61611"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "82df3cba9bbffb99bc17e36d7e0e9097e6e8db8c",
          "message": "fix: build the TrackedList uuid tree for lists with equal items (merges PR #101, addresses #56)\n\nfix: label list uuid-tree children by position\n\nTrackedList._tracking_tree_children used self.index(item), which raised\nValueError or mislabelled lists with equal items. Iterate with enumerate.\n\nAddresses #56\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T16:34:25Z",
          "tree_id": "d9144eeb55cfe8c52d1a809c62b89bf00c82b2f8",
          "url": "https://github.com/endavis/pydatatracker/commit/82df3cba9bbffb99bc17e36d7e0e9097e6e8db8c"
        },
        "date": 1793896523524,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 443.64563252461994,
            "unit": "iter/sec",
            "range": "stddev: 0.00043692347784791627",
            "extra": "mean: 2.254051266794575 msec\nrounds: 521"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 160.65261732491146,
            "unit": "iter/sec",
            "range": "stddev: 0.0000709646958508249",
            "extra": "mean: 6.224610695122089 msec\nrounds: 164"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 511.5507409043221,
            "unit": "iter/sec",
            "range": "stddev: 0.00003312027240844797",
            "extra": "mean: 1.954840292543013 msec\nrounds: 523"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 548.600607518795,
            "unit": "iter/sec",
            "range": "stddev: 0.0001407961993942642",
            "extra": "mean: 1.8228197094472596 msec\nrounds: 561"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 534.4140433556246,
            "unit": "iter/sec",
            "range": "stddev: 0.00003746738901486401",
            "extra": "mean: 1.8712083120438365 msec\nrounds: 548"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 78607.28846614878,
            "unit": "iter/sec",
            "range": "stddev: 6.139573004740857e-7",
            "extra": "mean: 12.721466666931747 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 60174.747468849,
            "unit": "iter/sec",
            "range": "stddev: 0.00000425076476617479",
            "extra": "mean: 16.61826666605748 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32051.145080221453,
            "unit": "iter/sec",
            "range": "stddev: 0.0000065713287843426785",
            "extra": "mean: 31.20013333367903 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 53117.08776727215,
            "unit": "iter/sec",
            "range": "stddev: 0.000006384929035709532",
            "extra": "mean: 18.826333333284616 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 39867.374533275535,
            "unit": "iter/sec",
            "range": "stddev: 0.000003388376888301046",
            "extra": "mean: 25.083166667153968 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34794.1462330674,
            "unit": "iter/sec",
            "range": "stddev: 0.0000049887871075111254",
            "extra": "mean: 28.740466666477005 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 61065.221726255804,
            "unit": "iter/sec",
            "range": "stddev: 0.000004349928909811003",
            "extra": "mean: 16.375933333752833 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 43915.763708957245,
            "unit": "iter/sec",
            "range": "stddev: 0.0000038532185980912506",
            "extra": "mean: 22.77086666708783 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 37124.02642270649,
            "unit": "iter/sec",
            "range": "stddev: 0.000004928299670637427",
            "extra": "mean: 26.93673333311608 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16015.992475271034,
            "unit": "iter/sec",
            "range": "stddev: 0.000008017186683363295",
            "extra": "mean: 62.437591772349855 usec\nrounds: 17429"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 65373.14994042702,
            "unit": "iter/sec",
            "range": "stddev: 0.000004164086899471765",
            "extra": "mean: 15.29679999986655 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 58114.55720626133,
            "unit": "iter/sec",
            "range": "stddev: 0.000001777998050232009",
            "extra": "mean: 17.207392572067274 usec\nrounds: 61013"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "82e600c1fa83df6559ef9ed6974dd75f93fc6a44",
          "message": "refactor: remove unreachable lock branches and string sentinels (merges PR #102, addresses #71)\n\nrefactor: remove unreachable lock branches and string sentinels (addresses #71)\n\nEvery mutator is wrapped in check_lock, which raises before the body runs,\nso the `if not self._tracking_locked:` branches and their fallbacks in\nTrackedDict and TrackedList could never execute. Drop them. popitem and\nlist pop now take their value from the underlying container first, so the\nstring sentinels are gone.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T16:38:20Z",
          "tree_id": "41f2195832c111ceeaf38e82fc6cf87a6fcc72d3",
          "url": "https://github.com/endavis/pydatatracker/commit/82e600c1fa83df6559ef9ed6974dd75f93fc6a44"
        },
        "date": 1793896761854,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 502.333034854965,
            "unit": "iter/sec",
            "range": "stddev: 0.000026050855724669075",
            "extra": "mean: 1.990711202755604 msec\nrounds: 508"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 160.28607367678978,
            "unit": "iter/sec",
            "range": "stddev: 0.00006248723439434546",
            "extra": "mean: 6.238845191357413 msec\nrounds: 162"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 492.922426123062,
            "unit": "iter/sec",
            "range": "stddev: 0.00004175635149452738",
            "extra": "mean: 2.0287167858545394 msec\nrounds: 509"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 531.1684720828162,
            "unit": "iter/sec",
            "range": "stddev: 0.00006078961346618702",
            "extra": "mean: 1.8826418595192653 msec\nrounds: 541"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 522.6972649076587,
            "unit": "iter/sec",
            "range": "stddev: 0.00003297273760187314",
            "extra": "mean: 1.9131533052438356 msec\nrounds: 534"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 79266.72991037973,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010973955176180181",
            "extra": "mean: 12.615633332302423 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 61317.467091179,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018756383345460648",
            "extra": "mean: 16.308566668499225 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35552.22681174709,
            "unit": "iter/sec",
            "range": "stddev: 0.000007902008382940722",
            "extra": "mean: 28.127633334899354 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 55805.64752419633,
            "unit": "iter/sec",
            "range": "stddev: 0.000004931807710180775",
            "extra": "mean: 17.919333335688254 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 37492.31407972708,
            "unit": "iter/sec",
            "range": "stddev: 0.000006207601213100224",
            "extra": "mean: 26.672133330407632 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 35227.43418893039,
            "unit": "iter/sec",
            "range": "stddev: 0.000006093226073472329",
            "extra": "mean: 28.38696666458418 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 59948.32453670576,
            "unit": "iter/sec",
            "range": "stddev: 0.00000692652505850843",
            "extra": "mean: 16.681033335430584 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 38216.21972706062,
            "unit": "iter/sec",
            "range": "stddev: 0.000006052654993690358",
            "extra": "mean: 26.166900000627415 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 36514.51877977187,
            "unit": "iter/sec",
            "range": "stddev: 0.000006994327761409044",
            "extra": "mean: 27.386366667769835 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16099.629146279098,
            "unit": "iter/sec",
            "range": "stddev: 0.000004961265964111163",
            "extra": "mean: 62.113231982807335 usec\nrounds: 16984"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 68095.60759523102,
            "unit": "iter/sec",
            "range": "stddev: 0.000002870779693378775",
            "extra": "mean: 14.685234999944896 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 55403.10704519693,
            "unit": "iter/sec",
            "range": "stddev: 0.000004036264913886042",
            "extra": "mean: 18.04952922918595 usec\nrounds: 59239"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c501d146b94f7ed76d3f425c18949c91b1f26255",
          "message": "refactor: clean up small code smells across the package (merges PR #103, addresses #72)\n\nAddresses #72\n\n- use the \"__setattr__\" literal instead of sys._getframe()\n- drop the suppress(Exception) around a plain dict assignment\n- replace the format_data string sentinel with an identity sentinel and\n  narrow the literal_eval except clause\n- hash ChangeLogEntry by uuid, consistent with __eq__\n- log _tracking_debug through a module logger with lazy formatting\n- remove the unused noqa TrackBase re-export from the package root\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T16:42:06Z",
          "tree_id": "067a002cb35162d0084f0c38bc36300f67c5cbd5",
          "url": "https://github.com/endavis/pydatatracker/commit/c501d146b94f7ed76d3f425c18949c91b1f26255"
        },
        "date": 1793896986282,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 669.9776483955904,
            "unit": "iter/sec",
            "range": "stddev: 0.000016161290816931114",
            "extra": "mean: 1.4925871070396468 msec\nrounds: 682"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 208.52926785143006,
            "unit": "iter/sec",
            "range": "stddev: 0.000035013081655069735",
            "extra": "mean: 4.795489910377788 msec\nrounds: 212"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 659.6358760244802,
            "unit": "iter/sec",
            "range": "stddev: 0.000016426557669307768",
            "extra": "mean: 1.5159878902082158 msec\nrounds: 674"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 699.5166215481438,
            "unit": "iter/sec",
            "range": "stddev: 0.000013219848361683981",
            "extra": "mean: 1.4295585968877162 msec\nrounds: 707"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 682.7073079397807,
            "unit": "iter/sec",
            "range": "stddev: 0.000017161908834784317",
            "extra": "mean: 1.4647565484800797 msec\nrounds: 691"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 129482.80245642265,
            "unit": "iter/sec",
            "range": "stddev: 4.263917039062345e-7",
            "extra": "mean: 7.723033337470043 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 79794.02499622547,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036993289197296014",
            "extra": "mean: 12.532266670935618 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35874.01047887688,
            "unit": "iter/sec",
            "range": "stddev: 0.000005812505122183232",
            "extra": "mean: 27.875333330484864 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 96848.23556303859,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034193485216711145",
            "extra": "mean: 10.3254333358412 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 51178.20763590931,
            "unit": "iter/sec",
            "range": "stddev: 0.000002626164043559115",
            "extra": "mean: 19.539566667011364 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34598.24517784142,
            "unit": "iter/sec",
            "range": "stddev: 0.000008044440692848722",
            "extra": "mean: 28.90319999930095 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 101532.46329175666,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029367859374350477",
            "extra": "mean: 9.849066668721207 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 54674.58596399373,
            "unit": "iter/sec",
            "range": "stddev: 0.0000042654378641401365",
            "extra": "mean: 18.290033337583132 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 43498.62325980671,
            "unit": "iter/sec",
            "range": "stddev: 0.000004417477434169222",
            "extra": "mean: 22.989233337966652 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 23829.00299730641,
            "unit": "iter/sec",
            "range": "stddev: 0.000002121793382545479",
            "extra": "mean: 41.96566680162986 usec\nrounds: 24703"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 117852.60763186018,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012799711779303829",
            "extra": "mean: 8.485175000316758 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 79489.18787493004,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010328265929706898",
            "extra": "mean: 12.580327296505043 usec\nrounds: 82659"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "326b0364efa999ac91511b68b480259893788421",
          "message": "docs: state that observer configs are trusted code and exporters run inline (merges PR #104, addresses #73)\n\nDocument that config files import and call callables by dotted path, that\nobservers and exporters run synchronously under the tree lock, that their\nexceptions surface from the mutation, and a queue pattern for slow sinks.\n\nAddresses #73\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T16:45:46Z",
          "tree_id": "c46bcb9ca4a1d4eafdefc08fd0625429c1b4d54c",
          "url": "https://github.com/endavis/pydatatracker/commit/326b0364efa999ac91511b68b480259893788421"
        },
        "date": 1793897205773,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 487.0742633732218,
            "unit": "iter/sec",
            "range": "stddev: 0.00025014405227567364",
            "extra": "mean: 2.053075013806976 msec\nrounds: 507"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 158.965467116025,
            "unit": "iter/sec",
            "range": "stddev: 0.00006839084706329696",
            "extra": "mean: 6.29067443478227 msec\nrounds: 161"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 500.271308698208,
            "unit": "iter/sec",
            "range": "stddev: 0.00003686892240738193",
            "extra": "mean: 1.9989153537550899 msec\nrounds: 506"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 528.2225299323957,
            "unit": "iter/sec",
            "range": "stddev: 0.00004123674812257595",
            "extra": "mean: 1.8931415139145704 msec\nrounds: 539"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 516.1017308373551,
            "unit": "iter/sec",
            "range": "stddev: 0.00004642149594031454",
            "extra": "mean: 1.9376024923953243 msec\nrounds: 526"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 81391.68936890701,
            "unit": "iter/sec",
            "range": "stddev: 4.892109011338563e-7",
            "extra": "mean: 12.286266666213425 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 59347.76803200727,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024629650211806078",
            "extra": "mean: 16.84983333258098 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 30229.989762742294,
            "unit": "iter/sec",
            "range": "stddev: 0.000006065668902641099",
            "extra": "mean: 33.07973333264158 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 53892.183297609125,
            "unit": "iter/sec",
            "range": "stddev: 0.000004476113613681402",
            "extra": "mean: 18.555566666833556 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 40937.9707865045,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029536131048264747",
            "extra": "mean: 24.4272000000952 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28977.331998563986,
            "unit": "iter/sec",
            "range": "stddev: 0.000005905654023987129",
            "extra": "mean: 34.50973333395761 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 61206.12795744145,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036574725277245025",
            "extra": "mean: 16.338233333357266 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 41993.9864607988,
            "unit": "iter/sec",
            "range": "stddev: 0.000004876778501116753",
            "extra": "mean: 23.81293333352611 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 33813.37048270701,
            "unit": "iter/sec",
            "range": "stddev: 0.0000053510252094056716",
            "extra": "mean: 29.574100000218095 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 15893.440903341398,
            "unit": "iter/sec",
            "range": "stddev: 0.000006309898135342897",
            "extra": "mean: 62.91903723565377 usec\nrounds: 16973"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 68864.90324251862,
            "unit": "iter/sec",
            "range": "stddev: 0.00000317245882461952",
            "extra": "mean: 14.52118500012034 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 58353.686188483756,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020826898701951325",
            "extra": "mean: 17.13687798179496 usec\nrounds: 61163"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8363a20116cbaa2b5369b62884bb31d0e5c7b1c5",
          "message": "test: guard the TrackedAttr benchmark against measuring untracked writes (merges PR #105, addresses #77)\n\nAdd a plain test that fails if the benchmarked _Monitored/_Declared objects\nstop monitoring a-d or stop recording a change entry for the timed write.\nThe benchmark and the guard now share one _update helper.\n\n#76 already fixed the registration order, so the first criterion held.\n\nAddresses #77\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T17:11:49Z",
          "tree_id": "f1b6108c92ea62862dfaf4042b9a2fa3239dd2e5",
          "url": "https://github.com/endavis/pydatatracker/commit/8363a20116cbaa2b5369b62884bb31d0e5c7b1c5"
        },
        "date": 1793898778750,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 671.9477226224855,
            "unit": "iter/sec",
            "range": "stddev: 0.00012551614253400662",
            "extra": "mean: 1.4882110115608223 msec\nrounds: 692"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 214.46229412039378,
            "unit": "iter/sec",
            "range": "stddev: 0.00017080765614415556",
            "extra": "mean: 4.662824316514235 msec\nrounds: 218"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 681.3592531621567,
            "unit": "iter/sec",
            "range": "stddev: 0.000027418435929301362",
            "extra": "mean: 1.4676545381295496 msec\nrounds: 695"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 709.9699399120294,
            "unit": "iter/sec",
            "range": "stddev: 0.000019843825475898722",
            "extra": "mean: 1.4085103379502342 msec\nrounds: 722"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 702.6117025955109,
            "unit": "iter/sec",
            "range": "stddev: 0.00001434364377475333",
            "extra": "mean: 1.4232612356240437 msec\nrounds: 713"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 130855.22613489842,
            "unit": "iter/sec",
            "range": "stddev: 3.32670644171346e-7",
            "extra": "mean: 7.642033333610243 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 78378.30070385612,
            "unit": "iter/sec",
            "range": "stddev: 0.000001993871030791896",
            "extra": "mean: 12.758633333713002 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35756.85339572618,
            "unit": "iter/sec",
            "range": "stddev: 0.000004837884820493938",
            "extra": "mean: 27.96666666758559 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 96117.80197591602,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030455728777543157",
            "extra": "mean: 10.40390000023687 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 53477.651687021214,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030766431167522458",
            "extra": "mean: 18.699400000817455 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 40819.4921244038,
            "unit": "iter/sec",
            "range": "stddev: 0.000003485269349288125",
            "extra": "mean: 24.498099999685035 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 90170.51244341806,
            "unit": "iter/sec",
            "range": "stddev: 0.00000575072925731492",
            "extra": "mean: 11.09009999945935 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 57356.98990234192,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034702030682399987",
            "extra": "mean: 17.434666667526244 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 43076.52544778389,
            "unit": "iter/sec",
            "range": "stddev: 0.000004342926121066319",
            "extra": "mean: 23.214499999824056 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 23729.669010753805,
            "unit": "iter/sec",
            "range": "stddev: 0.000002244502043352922",
            "extra": "mean: 42.14133789842666 usec\nrounds: 24534"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 119314.51425206373,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011714810263707664",
            "extra": "mean: 8.381210000045769 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 77667.97642736023,
            "unit": "iter/sec",
            "range": "stddev: 0.000003055615221340624",
            "extra": "mean: 12.875319352954433 usec\nrounds: 84261"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "dbfe7d7170b98bb8bd6bc11fd34669ff227dfe6e",
          "message": "feat: record the permutation for TrackedList.sort and reverse (merges PR #106, addresses #93)\n\nsort (including reverse=True and key=) and reverse now record the old\nindexes in their new order as value and every index as location. A no-op\nreorder still records nothing. Format documented in docs/usage/basics.md.\n\nAddresses #93\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T17:14:42Z",
          "tree_id": "82e2b715d162a6346235be66c6c8da019d5b647e",
          "url": "https://github.com/endavis/pydatatracker/commit/dbfe7d7170b98bb8bd6bc11fd34669ff227dfe6e"
        },
        "date": 1793898947441,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 508.8075390456666,
            "unit": "iter/sec",
            "range": "stddev: 0.000067576856019748",
            "extra": "mean: 1.9653796833978276 msec\nrounds: 518"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 159.2486129697081,
            "unit": "iter/sec",
            "range": "stddev: 0.00006375503584253117",
            "extra": "mean: 6.279489543750172 msec\nrounds: 160"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 504.1862423411728,
            "unit": "iter/sec",
            "range": "stddev: 0.00012915530953888933",
            "extra": "mean: 1.9833940635835914 msec\nrounds: 519"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 532.1055795244781,
            "unit": "iter/sec",
            "range": "stddev: 0.00003738500726509262",
            "extra": "mean: 1.8793262812497862 msec\nrounds: 544"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 522.9011221467697,
            "unit": "iter/sec",
            "range": "stddev: 0.00002987930119455531",
            "extra": "mean: 1.9124074469270627 msec\nrounds: 537"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 82277.43951986043,
            "unit": "iter/sec",
            "range": "stddev: 9.391713503080247e-7",
            "extra": "mean: 12.15400000091904 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 53393.32369963619,
            "unit": "iter/sec",
            "range": "stddev: 0.00000646819609713044",
            "extra": "mean: 18.728933333041674 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32997.092954950596,
            "unit": "iter/sec",
            "range": "stddev: 0.000005052741856533478",
            "extra": "mean: 30.30570000106536 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 60447.31008842593,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029466781108074398",
            "extra": "mean: 16.543333335050647 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 38277.804998090956,
            "unit": "iter/sec",
            "range": "stddev: 0.000005399247683986423",
            "extra": "mean: 26.124799999630945 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 33763.06208428893,
            "unit": "iter/sec",
            "range": "stddev: 0.000004995617590903961",
            "extra": "mean: 29.61816666697814 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 59752.386106486134,
            "unit": "iter/sec",
            "range": "stddev: 0.000005669781810904518",
            "extra": "mean: 16.73573333486426 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 44089.054013317524,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035711178416718054",
            "extra": "mean: 22.681366665248486 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 37473.06623100605,
            "unit": "iter/sec",
            "range": "stddev: 0.000005198567437558577",
            "extra": "mean: 26.685833335212315 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16073.240505210291,
            "unit": "iter/sec",
            "range": "stddev: 0.000009408183830828998",
            "extra": "mean: 62.21520792125524 usec\nrounds: 17598"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 72562.20032003995,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020885270713946204",
            "extra": "mean: 13.781279999633966 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 56399.13462080836,
            "unit": "iter/sec",
            "range": "stddev: 0.000005192854142736286",
            "extra": "mean: 17.730768507768058 usec\nrounds: 61920"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c3782c0bd0ff6b2abb3a939fe1d83456cb6a19f7",
          "message": "feat: generate change and object ids with getrandbits instead of uuid4 (merges PR #107, addresses #68)\n\nChange-entry and object ids now come from random.getrandbits(128),\nformatted as 32 lowercase hex characters. uuid4().hex cost about a\nquarter of a default tracked write. The ids keep their format but are\nno longer version-4 UUIDs; the docs now describe them as opaque.\n\nAddresses #68\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sceyzGx67XLdcr5dPL\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-05T18:14:25Z",
          "tree_id": "d90b6d9f0cb9392a90bab8c3cb90d0d86c2083ee",
          "url": "https://github.com/endavis/pydatatracker/commit/c3782c0bd0ff6b2abb3a939fe1d83456cb6a19f7"
        },
        "date": 1793902523855,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 740.6817622472855,
            "unit": "iter/sec",
            "range": "stddev: 0.000032152028334516286",
            "extra": "mean: 1.3501074968633262 msec\nrounds: 797"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 215.96896843711014,
            "unit": "iter/sec",
            "range": "stddev: 0.00006613381993216537",
            "extra": "mean: 4.63029483928474 msec\nrounds: 224"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 753.3809487238285,
            "unit": "iter/sec",
            "range": "stddev: 0.00002796733296564639",
            "extra": "mean: 1.327349731492316 msec\nrounds: 797"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 794.5477872937616,
            "unit": "iter/sec",
            "range": "stddev: 0.000029403293770553463",
            "extra": "mean: 1.2585775405731237 msec\nrounds: 838"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 779.509641551667,
            "unit": "iter/sec",
            "range": "stddev: 0.00002490859656371903",
            "extra": "mean: 1.2828577694169785 msec\nrounds: 824"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 126476.61448499783,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011823878115723931",
            "extra": "mean: 7.906599999311462 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 74617.21370988715,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022992126687839147",
            "extra": "mean: 13.401733330435187 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26936.9459939216,
            "unit": "iter/sec",
            "range": "stddev: 0.0000057679769901391254",
            "extra": "mean: 37.12373333731496 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 92212.6423413453,
            "unit": "iter/sec",
            "range": "stddev: 0.000006291713102402137",
            "extra": "mean: 10.844500001401988 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 57340.43590363874,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035850920360297763",
            "extra": "mean: 17.43969999949968 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 39820.54209224226,
            "unit": "iter/sec",
            "range": "stddev: 0.000004252533926318436",
            "extra": "mean: 25.11266666544998 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 101643.23226475719,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036091924151428748",
            "extra": "mean: 9.838333332368165 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 70205.65577001634,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030751559916499495",
            "extra": "mean: 14.243866666182232 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 42677.8349792874,
            "unit": "iter/sec",
            "range": "stddev: 0.000004371028650532705",
            "extra": "mean: 23.43136666809187 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 25893.1462353045,
            "unit": "iter/sec",
            "range": "stddev: 0.000003344087912893868",
            "extra": "mean: 38.62025846192963 usec\nrounds: 29308"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 111825.23952054775,
            "unit": "iter/sec",
            "range": "stddev: 0.000003084284648222113",
            "extra": "mean: 8.942524999611123 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 82012.3604721804,
            "unit": "iter/sec",
            "range": "stddev: 0.000001256021634282539",
            "extra": "mean: 12.193283966496882 usec\nrounds: 92525"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e90cc19dcd799909f94ea8f9b7e4abd601e6d129",
          "message": "docs: fill the Unreleased changelog section for 0.2.0 (merges PR #109, addresses #108)\n\nCHANGELOG.md is hand-written and its Unreleased section was empty, so\ndoit release refused to cut 0.2.0. Add the entries for the 45 commits\nsince v0.1.2: migration notes for the seven breaking changes, then\nAdded, Changed and Fixed.\n\nAddresses #108\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sd7BaBaLkjNCSm7HiE\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-06T12:35:13Z",
          "tree_id": "c7d907d55b5ab4e68f10f58007a0a73362fd9f19",
          "url": "https://github.com/endavis/pydatatracker/commit/e90cc19dcd799909f94ea8f9b7e4abd601e6d129"
        },
        "date": 1793968568138,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 655.3212096284718,
            "unit": "iter/sec",
            "range": "stddev: 0.0002856019952944486",
            "extra": "mean: 1.5259692274677643 msec\nrounds: 699"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 174.78096565409757,
            "unit": "iter/sec",
            "range": "stddev: 0.000042373285690121465",
            "extra": "mean: 5.721446819209492 msec\nrounds: 177"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 631.6113394824313,
            "unit": "iter/sec",
            "range": "stddev: 0.0001892519160435436",
            "extra": "mean: 1.5832521322676723 msec\nrounds: 688"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 715.0456890942411,
            "unit": "iter/sec",
            "range": "stddev: 0.00008653632058821219",
            "extra": "mean: 1.3985120325202083 msec\nrounds: 738"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 708.355560713072,
            "unit": "iter/sec",
            "range": "stddev: 0.000022759651538350493",
            "extra": "mean: 1.411720406335685 msec\nrounds: 726"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 104582.45453509939,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026793597190756826",
            "extra": "mean: 9.56183333471472 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 79477.98855770078,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011405601884795766",
            "extra": "mean: 12.582100002115718 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 49442.69838641153,
            "unit": "iter/sec",
            "range": "stddev: 0.000003018526232017996",
            "extra": "mean: 20.22543333263608 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 79914.11894360269,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025404437810284922",
            "extra": "mean: 12.513433335925583 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 55941.86521203936,
            "unit": "iter/sec",
            "range": "stddev: 0.000002473165583064841",
            "extra": "mean: 17.87570000052104 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 43008.03963503914,
            "unit": "iter/sec",
            "range": "stddev: 0.0000045059388082350284",
            "extra": "mean: 23.251466667299308 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 82765.92691862736,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029672554398147066",
            "extra": "mean: 12.082266667334807 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 56910.229810072546,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029537481135207755",
            "extra": "mean: 17.571533331306455 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 43855.48156417069,
            "unit": "iter/sec",
            "range": "stddev: 0.000005549735972467716",
            "extra": "mean: 22.802166669559178 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 21839.364528713726,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037051659619939057",
            "extra": "mean: 45.78887809144954 usec\nrounds: 22804"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 91041.7636005946,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018751942651433134",
            "extra": "mean: 10.983969998505927 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 68364.01341332949,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014289832458483589",
            "extra": "mean: 14.6275788981842 usec\nrounds: 71757"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c4e9b10384a0e3f51422eb7d360bfcfc80f8b532",
          "message": "release: v0.2.0 (merges PR #110)\n\nchore: update changelog for v0.2.0",
          "timestamp": "2026-11-06T12:38:15Z",
          "tree_id": "ea9eac01cef146bb80b751d12e7fc87261a6936b",
          "url": "https://github.com/endavis/pydatatracker/commit/c4e9b10384a0e3f51422eb7d360bfcfc80f8b532"
        },
        "date": 1793968750781,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 911.782531671814,
            "unit": "iter/sec",
            "range": "stddev: 0.00003212557979700237",
            "extra": "mean: 1.0967527510824684 msec\nrounds: 924"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 233.1482020693771,
            "unit": "iter/sec",
            "range": "stddev: 0.000027275457785766125",
            "extra": "mean: 4.289117355931544 msec\nrounds: 236"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 906.320957193929,
            "unit": "iter/sec",
            "range": "stddev: 0.000029819308376428282",
            "extra": "mean: 1.1033618852819114 msec\nrounds: 924"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 974.1167871272379,
            "unit": "iter/sec",
            "range": "stddev: 0.000012044701376020092",
            "extra": "mean: 1.0265709545454957 msec\nrounds: 990"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 943.7932239423128,
            "unit": "iter/sec",
            "range": "stddev: 0.000022122972906946456",
            "extra": "mean: 1.0595541212119604 msec\nrounds: 957"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 172534.76578524843,
            "unit": "iter/sec",
            "range": "stddev: 3.0927032283088513e-7",
            "extra": "mean: 5.79593333232727 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 102255.0650333287,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021213565756080886",
            "extra": "mean: 9.77946666675204 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 53581.66649952751,
            "unit": "iter/sec",
            "range": "stddev: 0.000003256947129938827",
            "extra": "mean: 18.66309999911664 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 124751.0177684992,
            "unit": "iter/sec",
            "range": "stddev: 0.000002580445201388925",
            "extra": "mean: 8.015966666145383 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 58213.09096707175,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022903335061672476",
            "extra": "mean: 17.178266664548875 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 47412.98926625129,
            "unit": "iter/sec",
            "range": "stddev: 0.000005072508451294024",
            "extra": "mean: 21.091266665015002 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 129412.42443196353,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027397648955503993",
            "extra": "mean: 7.727233334738534 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 71132.69329404386,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025773931843609817",
            "extra": "mean: 14.058233333950437 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 56498.87755326272,
            "unit": "iter/sec",
            "range": "stddev: 0.000004041578044183244",
            "extra": "mean: 17.69946666740907 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 31335.21628650747,
            "unit": "iter/sec",
            "range": "stddev: 0.000002181409595850742",
            "extra": "mean: 31.912975830665854 usec\nrounds: 32686"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 151031.16530751702,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012422818873457087",
            "extra": "mean: 6.621149998835563 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 93784.45101320163,
            "unit": "iter/sec",
            "range": "stddev: 9.063095715751147e-7",
            "extra": "mean: 10.662748346836667 usec\nrounds: 97992"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b6f41c8a0adabe048e919b787c0aae9bd06f2aa6",
          "message": "chore(deps): bump pymdown-extensions from 12.3 to 13.0 (merges PR #120)\n\nBumps [pymdown-extensions](https://github.com/facelessuser/pymdown-extensions) from 12.3 to 13.0.\n- [Release notes](https://github.com/facelessuser/pymdown-extensions/releases)\n- [Commits](https://github.com/facelessuser/pymdown-extensions/compare/12.3...13.0)\n\n---\nupdated-dependencies:\n- dependency-name: pymdown-extensions\n  dependency-version: '13.0'\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-11-16T13:30:50Z",
          "tree_id": "6e48311076a48f0eafe0ca2802dbe453d07915da",
          "url": "https://github.com/endavis/pydatatracker/commit/b6f41c8a0adabe048e919b787c0aae9bd06f2aa6"
        },
        "date": 1794835917765,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 643.9657614205561,
            "unit": "iter/sec",
            "range": "stddev: 0.00005721232669673996",
            "extra": "mean: 1.5528775905632781 msec\nrounds: 657"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 153.73834711480933,
            "unit": "iter/sec",
            "range": "stddev: 0.0012261124741292603",
            "extra": "mean: 6.504558028409243 msec\nrounds: 176"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 645.7839482026757,
            "unit": "iter/sec",
            "range": "stddev: 0.000024615610126025908",
            "extra": "mean: 1.548505506807914 msec\nrounds: 661"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 687.2412596007659,
            "unit": "iter/sec",
            "range": "stddev: 0.00003145463775376424",
            "extra": "mean: 1.4550930783476572 msec\nrounds: 702"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 678.6173225197116,
            "unit": "iter/sec",
            "range": "stddev: 0.000029661898282743666",
            "extra": "mean: 1.473584547307151 msec\nrounds: 687"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 106303.81630903184,
            "unit": "iter/sec",
            "range": "stddev: 5.165123093422085e-7",
            "extra": "mean: 9.40699999982068 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 72455.19250390117,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034426859150089764",
            "extra": "mean: 13.801633332851301 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 36074.862553924235,
            "unit": "iter/sec",
            "range": "stddev: 0.00000599122258988158",
            "extra": "mean: 27.72013333398604 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 71113.1338835518,
            "unit": "iter/sec",
            "range": "stddev: 0.00000387851113740191",
            "extra": "mean: 14.062100000226488 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 39286.24745615176,
            "unit": "iter/sec",
            "range": "stddev: 0.000005153057267191803",
            "extra": "mean: 25.454200000041283 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28834.37056914649,
            "unit": "iter/sec",
            "range": "stddev: 0.000006616893813385218",
            "extra": "mean: 34.680833334022054 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 75376.31625742307,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034067002900616533",
            "extra": "mean: 13.266766666930607 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 48497.23242443533,
            "unit": "iter/sec",
            "range": "stddev: 0.000004944125325630269",
            "extra": "mean: 20.61973333340461 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 31566.85227936227,
            "unit": "iter/sec",
            "range": "stddev: 0.000006838205887844135",
            "extra": "mean: 31.67880000039721 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 21719.772235495704,
            "unit": "iter/sec",
            "range": "stddev: 0.0000046502138063297765",
            "extra": "mean: 46.04099845788172 usec\nrounds: 22696"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 88846.51897187429,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024217752304318995",
            "extra": "mean: 11.255364999911421 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 67525.26394167132,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015265032524980292",
            "extra": "mean: 14.809271991351345 usec\nrounds: 70289"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "039f490bc81c9eacbb0497ae62cb159e1f4f8dac",
          "message": "chore(deps): bump cyclonedx-bom from 7.6.0 to 8.0.1 (merges PR #122)\n\nBumps [cyclonedx-bom](https://github.com/CycloneDX/cyclonedx-python) from 7.6.0 to 8.0.1.\n- [Release notes](https://github.com/CycloneDX/cyclonedx-python/releases)\n- [Changelog](https://github.com/CycloneDX/cyclonedx-python/blob/main/CHANGELOG.md)\n- [Commits](https://github.com/CycloneDX/cyclonedx-python/compare/v7.6.0...v8.0.1)\n\n---\nupdated-dependencies:\n- dependency-name: cyclonedx-bom\n  dependency-version: 8.0.1\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-11-16T14:52:34Z",
          "tree_id": "1c80c4d8b0a84ba9ddd67c1aab659326ab7b3ca4",
          "url": "https://github.com/endavis/pydatatracker/commit/039f490bc81c9eacbb0497ae62cb159e1f4f8dac"
        },
        "date": 1794840812798,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 899.120067762261,
            "unit": "iter/sec",
            "range": "stddev: 0.000029530878169823813",
            "extra": "mean: 1.1121985103600347 msec\nrounds: 917"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 228.89621010266728,
            "unit": "iter/sec",
            "range": "stddev: 0.00020818376578177132",
            "extra": "mean: 4.368792299144962 msec\nrounds: 234"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 907.4897281076193,
            "unit": "iter/sec",
            "range": "stddev: 0.000019629740501544118",
            "extra": "mean: 1.101940847402528 msec\nrounds: 924"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 952.2615296415001,
            "unit": "iter/sec",
            "range": "stddev: 0.000019778764164113947",
            "extra": "mean: 1.050131680082122 msec\nrounds: 969"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 931.1089265226609,
            "unit": "iter/sec",
            "range": "stddev: 0.00003110554685632134",
            "extra": "mean: 1.0739881999999947 msec\nrounds: 950"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 173621.15862413397,
            "unit": "iter/sec",
            "range": "stddev: 4.445092870714086e-7",
            "extra": "mean: 5.7596666669231436 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 99956.01933979845,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015370784561678242",
            "extra": "mean: 10.004400001169719 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 40142.532751055405,
            "unit": "iter/sec",
            "range": "stddev: 0.0000042464424432699736",
            "extra": "mean: 24.911233334516208 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 119899.76376987963,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030546641236238645",
            "extra": "mean: 8.340300001918877 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 62698.283322151656,
            "unit": "iter/sec",
            "range": "stddev: 0.00000330342681581926",
            "extra": "mean: 15.949399999707715 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 41812.13806595978,
            "unit": "iter/sec",
            "range": "stddev: 0.000004445811611188743",
            "extra": "mean: 23.9164999986959 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 116885.6974659757,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029145535823967494",
            "extra": "mean: 8.555366667432432 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 62718.07597527267,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031993141772339963",
            "extra": "mean: 15.944366667023738 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 46636.28054067138,
            "unit": "iter/sec",
            "range": "stddev: 0.000004662066943943381",
            "extra": "mean: 21.442533332560743 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 31801.257908487278,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021354115267695544",
            "extra": "mean: 31.445297002956444 usec\nrounds: 32966"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 147017.85311094462,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015865075295492673",
            "extra": "mean: 6.80189500009476 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 94819.2569097604,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012377826380545213",
            "extra": "mean: 10.54638089973328 usec\nrounds: 99454"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a9768db4f8aa39ff662c0a5ed5bb3722c1d71a49",
          "message": "chore(deps): bump virtualenv from 21.14.12 to 21.15.14 (merges PR #143, addresses #142)\n\nFixes PYSEC-2026-4402 (fixed in 21.14.13), which failed `doit audit`.\nvirtualenv is a transitive dev dependency via pre-commit; lockfile-only change.\n\nAddresses #142\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdZnEBqCm2hokiogHD\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T10:21:44Z",
          "tree_id": "659d14337c2a41ff2c58c32d5fa114e02f221c65",
          "url": "https://github.com/endavis/pydatatracker/commit/a9768db4f8aa39ff662c0a5ed5bb3722c1d71a49"
        },
        "date": 1796034332446,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 1042.2427202554566,
            "unit": "iter/sec",
            "range": "stddev: 0.00003068710376396975",
            "extra": "mean: 959.4694024390951 usec\nrounds: 1066"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 289.8452348084405,
            "unit": "iter/sec",
            "range": "stddev: 0.0001568397906756393",
            "extra": "mean: 3.450117096666787 msec\nrounds: 300"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 943.0486976558083,
            "unit": "iter/sec",
            "range": "stddev: 0.00007194397023569232",
            "extra": "mean: 1.060390627213376 msec\nrounds: 1073"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 936.5378506008435,
            "unit": "iter/sec",
            "range": "stddev: 0.00004412301618896555",
            "extra": "mean: 1.067762503521285 msec\nrounds: 1136"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1061.3745322421935,
            "unit": "iter/sec",
            "range": "stddev: 0.000018635829429136566",
            "extra": "mean: 942.1744818838478 usec\nrounds: 1104"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 171922.72644798763,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016612174748593178",
            "extra": "mean: 5.81656666724939 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 87325.56718419355,
            "unit": "iter/sec",
            "range": "stddev: 0.00000334022859647534",
            "extra": "mean: 11.451399999392226 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31387.713592028824,
            "unit": "iter/sec",
            "range": "stddev: 0.000006465173426959966",
            "extra": "mean: 31.85960000138266 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 135989.04837542566,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027018810139571116",
            "extra": "mean: 7.353533331884894 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 76825.17408183377,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029079509613716004",
            "extra": "mean: 13.016566665176773 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 45016.9263690188,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030625922718554848",
            "extra": "mean: 22.21386666434455 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 141386.72095531787,
            "unit": "iter/sec",
            "range": "stddev: 0.000004035385838046685",
            "extra": "mean: 7.072800000192577 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 89377.48580358126,
            "unit": "iter/sec",
            "range": "stddev: 0.000002884858613343933",
            "extra": "mean: 11.18850000096927 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 47604.23741377127,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036136135464815478",
            "extra": "mean: 21.006533332486775 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 34814.085334386895,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027183820258129987",
            "extra": "mean: 28.724006114050354 usec\nrounds: 40235"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 131750.91698588984,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017630815485055773",
            "extra": "mean: 7.590080000028365 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 111995.07270702744,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012144383760407764",
            "extra": "mean: 8.928964246632004 usec\nrounds: 124240"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ebffb7bd30f3ae765d21c0d94dc8ab69ae019b0e",
          "message": "chore(deps): bump cyclonedx-bom from 8.0.1 to 9.0.0 (merges PR #134)\n\nBumps [cyclonedx-bom](https://github.com/CycloneDX/cyclonedx-python) from 8.0.1 to 9.0.0.\n- [Release notes](https://github.com/CycloneDX/cyclonedx-python/releases)\n- [Changelog](https://github.com/CycloneDX/cyclonedx-python/blob/main/CHANGELOG.md)\n- [Commits](https://github.com/CycloneDX/cyclonedx-python/compare/v8.0.1...v9.0.0)\n\n---\nupdated-dependencies:\n- dependency-name: cyclonedx-bom\n  dependency-version: 9.0.0\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-11-30T11:20:40Z",
          "tree_id": "33340af65db228b3c53c2e7a7f19af9c0753e2ca",
          "url": "https://github.com/endavis/pydatatracker/commit/ebffb7bd30f3ae765d21c0d94dc8ab69ae019b0e"
        },
        "date": 1796037702299,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 892.7185774084168,
            "unit": "iter/sec",
            "range": "stddev: 0.00008090599579978985",
            "extra": "mean: 1.1201738434782256 msec\nrounds: 920"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 228.56331468633613,
            "unit": "iter/sec",
            "range": "stddev: 0.00009452683902176536",
            "extra": "mean: 4.375155310345093 msec\nrounds: 232"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 903.3054381575308,
            "unit": "iter/sec",
            "range": "stddev: 0.000020647057459690157",
            "extra": "mean: 1.107045255965354 msec\nrounds: 922"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 969.8016021402481,
            "unit": "iter/sec",
            "range": "stddev: 0.000016751945146302185",
            "extra": "mean: 1.0311387378543273 msec\nrounds: 988"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 939.369211802037,
            "unit": "iter/sec",
            "range": "stddev: 0.000016532626698154434",
            "extra": "mean: 1.0645441509432185 msec\nrounds: 954"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 176277.71966582382,
            "unit": "iter/sec",
            "range": "stddev: 3.376118699073715e-7",
            "extra": "mean: 5.672866666846707 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 106916.04238920895,
            "unit": "iter/sec",
            "range": "stddev: 8.572936064831834e-7",
            "extra": "mean: 9.353133333907712 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 53462.30818113415,
            "unit": "iter/sec",
            "range": "stddev: 0.000004278440859743138",
            "extra": "mean: 18.704766666862344 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 120966.76640778236,
            "unit": "iter/sec",
            "range": "stddev: 0.000002741238808138659",
            "extra": "mean: 8.266733332599568 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 65978.7284592451,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031878359815052075",
            "extra": "mean: 15.156399999701383 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 41339.738236183046,
            "unit": "iter/sec",
            "range": "stddev: 0.000003696017954959877",
            "extra": "mean: 24.189800000347837 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 126301.4310011676,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028851927888175134",
            "extra": "mean: 7.917566666293396 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 73935.6956675392,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027366753541477024",
            "extra": "mean: 13.525266665463201 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 59550.27631302484,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031468142705614155",
            "extra": "mean: 16.792533333405874 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 31631.09076804449,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019689701577863657",
            "extra": "mean: 31.614464620684412 usec\nrounds: 32943"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 149778.73935356605,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014462200843419618",
            "extra": "mean: 6.67651500016575 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 94853.63262069075,
            "unit": "iter/sec",
            "range": "stddev: 0.000001047943115854641",
            "extra": "mean: 10.542558807408989 usec\nrounds: 100251"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b45b0e342e4b64ad2facd346f977e89c3051cf72",
          "message": "chore: give every noqa and nosec suppression a stated reason (merges PR #146, addresses #145)\n\npyproject-template now requires each suppression to carry a reason after a\nsecond `#` (`# noqa: X  # reason`). Add one to the 15 suppressions in\npydatatracker's own code that had none, and move the reason on the two C416\nsuppressions in test_bench_vs_stdlib.py from `- reason` to `# reason`.\nComment-only; no behaviour change.\n\nAddresses #145\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdZnEBqCm2hokiogHD\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T12:03:52Z",
          "tree_id": "010828efa0cbd2b99d79dba6fec26fbece115670",
          "url": "https://github.com/endavis/pydatatracker/commit/b45b0e342e4b64ad2facd346f977e89c3051cf72"
        },
        "date": 1796040289899,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 736.1004848243431,
            "unit": "iter/sec",
            "range": "stddev: 0.000034755140128652126",
            "extra": "mean: 1.3585101770971277 msec\nrounds: 751"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 196.31687155038546,
            "unit": "iter/sec",
            "range": "stddev: 0.0001096241488024839",
            "extra": "mean: 5.093805703517164 msec\nrounds: 199"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 733.6472727371676,
            "unit": "iter/sec",
            "range": "stddev: 0.000027610031419389573",
            "extra": "mean: 1.3630528418228776 msec\nrounds: 746"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 788.3303647514683,
            "unit": "iter/sec",
            "range": "stddev: 0.00003438734208795464",
            "extra": "mean: 1.2685037196496463 msec\nrounds: 799"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 767.4697689746948,
            "unit": "iter/sec",
            "range": "stddev: 0.00002358853412694408",
            "extra": "mean: 1.3029829192307536 msec\nrounds: 780"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 131296.7744853342,
            "unit": "iter/sec",
            "range": "stddev: 5.121995387735939e-7",
            "extra": "mean: 7.6163333327864775 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 61073.67521109693,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031132051604672977",
            "extra": "mean: 16.373666666424924 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32580.22337064986,
            "unit": "iter/sec",
            "range": "stddev: 0.000007376842809971573",
            "extra": "mean: 30.693466666065206 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 96733.62783711916,
            "unit": "iter/sec",
            "range": "stddev: 0.000003019793293786363",
            "extra": "mean: 10.33766666627874 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 44852.5025467405,
            "unit": "iter/sec",
            "range": "stddev: 0.000005843176090992686",
            "extra": "mean: 22.295299999323486 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 27182.38291629136,
            "unit": "iter/sec",
            "range": "stddev: 0.000005429932753313389",
            "extra": "mean: 36.788533333501995 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 99226.36510872698,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031036642580986334",
            "extra": "mean: 10.077966666462618 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 54303.65518281046,
            "unit": "iter/sec",
            "range": "stddev: 0.00000391171930905648",
            "extra": "mean: 18.414966665384704 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 32683.6192973406,
            "unit": "iter/sec",
            "range": "stddev: 0.000004422517487699495",
            "extra": "mean: 30.596366666202353 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 23579.64180476679,
            "unit": "iter/sec",
            "range": "stddev: 0.000002482202941141819",
            "extra": "mean: 42.40946526159031 usec\nrounds: 25289"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 101253.97991518879,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016376661297184873",
            "extra": "mean: 9.876154999908238 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 72930.70884942471,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010122819473847133",
            "extra": "mean: 13.711645146143237 usec\nrounds: 76764"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4c26fdd820d971735537c750a1df512669ac31ff",
          "message": "chore: synchronize with pyproject-template c414996 (merges PR #147, addresses #144)\n\nSyncs the following template improvements (f4a9ff2...c414996):\n- endavis/pyproject-template#1194 (fix: tag the release PR's merge commit in release_tag, not the tip of main)\n- endavis/pyproject-template#1195 (fix: probe the project venv in install_check_or_skip, not uv pip show)\n- endavis/pyproject-template#1202 (fix: head the release changelog section with the version, not Unreleased)\n- endavis/pyproject-template#1203 (fix: push in doit pr when the branch's upstream is another branch)\n- endavis/pyproject-template#1204 (fix: keep Unix execute bits when extracting the template zip)\n- endavis/pyproject-template#1205 (fix: say the environment does not match uv.lock in the drift warning)\n- endavis/pyproject-template#1206 (docs: warn that the ruff-fix hook deletes an import added before its first use)\n- endavis/pyproject-template#1207 (fix: list the default task's tasks without reopening doit's database)\n- endavis/pyproject-template#1209 (docs: tell contributors that commits to main must be signed)\n- endavis/pyproject-template#1211 (fix: require a linked issue on docs-only PRs, as CONTRIBUTING's rule does)\n- endavis/pyproject-template#1213 (fix: keep a merged worktree in place while anything is mounted inside it)\n- endavis/pyproject-template#1215 (docs: make AGENTS.md's changelog rule depend on update_changelog_on_bump)\n- endavis/pyproject-template#1217 (fix: reject closing keywords in commit messages)\n- endavis/pyproject-template#1219 (fix: make the Codecov upload opt-in and authenticate with OIDC)\n- endavis/pyproject-template#1222 (docs: say Dependabot rebases its own PRs; manual rebase is the fallback)\n- endavis/pyproject-template#1223 (chore: group dependabot minor/patch updates into one PR per ecosystem)\n- endavis/pyproject-template#1230 (feat: enforce conventional type prefix on issue titles in doit issue)\n- endavis/pyproject-template#1232 (chore: group type stubs and build requirements into dev-dependencies)\n- endavis/pyproject-template#1237 (docs: record the heredoc mv-plus-pipe block as an accepted false positive)\n- endavis/pyproject-template#1239 (feat: let a project add rebuildable names for doit pr_merge's worktree removal)\n- endavis/pyproject-template#1243 (chore: share pre-commit's hook cache across projects instead of tmp/.pre-commit)\n- endavis/pyproject-template#1244 (feat: give unresolvable write targets their own block reason in the dangerous-command hook)\n- endavis/pyproject-template#1246 (chore: remove stale nosec ids and give every nosec and noqa a reason)\n- endavis/pyproject-template#1247 (chore: remove nosec comments bandit never applies and guard against them)\n- endavis/pyproject-template#1248 (fix: number any ADR heading in a body and add new ADRs to the index and nav)\n- endavis/pyproject-template#1250 (fix: anchor bandit exclude_dirs entries so they cannot match inside src or tools)\n- endavis/pyproject-template#1252 (fix: keep the checkout revision out of the hook's pathspec checks)\n- endavis/pyproject-template#1254 (fix: stop the template update check caching the template head)\n- endavis/pyproject-template#1262 (fix: run CI jobs on the Python that setup-python installs)\n- endavis/pyproject-template#1263 (fix: place doit adr nav entries beside their series, not after a group header)\n- endavis/pyproject-template#1264 (feat: run coverage in its own CI job instead of a matrix step)\n- endavis/pyproject-template#1267 (chore: use setup-uv's built-in cache instead of a separate actions/cache step)\n- endavis/pyproject-template#1270 (fix: build project name and repo URLs from the PyPI and repo names when configuring)\n- endavis/pyproject-template#1271 (fix: allow documented paths that configuration renames or sheds)\n- endavis/pyproject-template#1273 (fix: catch selected tests that read files mutmut does not copy into mutants/)\n- endavis/pyproject-template#1276 (fix: count a path built from __file__ only when git tracks it)\n- endavis/pyproject-template#1277 (fix: reject an also_copy file entry under a subdirectory)\n- endavis/pyproject-template#1279 (fix: scan only committed markdown in test_docs_dev_sync)\n- endavis/pyproject-template#1281 (fix: judge the merge and bare-push branch checks where the git command runs)\n- endavis/pyproject-template#1286 (feat: point implement-issue and mutation-triage at a portable-tests rule)\n- endavis/pyproject-template#1289 (fix: reconfigure doit's stdout and stderr to UTF-8 at startup)\n- endavis/pyproject-template#1290 (fix: ship a .gitattributes that checks text files out with LF)\n- endavis/pyproject-template#1294 (fix: isolate test git fixtures from the developer's global git config)\n- endavis/pyproject-template#1295 (fix: run the doit optional-tool guard without a POSIX shell)\n- endavis/pyproject-template#1296 (chore: run doit tasks in the Windows CI job on Git's default line endings)\n- endavis/pyproject-template#1298 (fix: pass the doit publish token to uv publish through UV_PUBLISH_TOKEN)\n- endavis/pyproject-template#1300 (fix: keep the CmdAction subclass ignore valid when disallow_subclassing_any is off)\n- endavis/pyproject-template#1303 (fix: keep doit tooling type-clean when a project follows doit's untyped imports)\n- endavis/pyproject-template#1304 (fix: make the mutmut path-scanner self-tests independent of tracked files)\n- endavis/pyproject-template#1307 (feat: type-check shipped tooling under variant downstream mypy configs)\n- endavis/pyproject-template#1309 (fix: check only the Windows doit-task steps in TestWindowsDoitTasks)\n- endavis/pyproject-template#1310 (fix: follow only an unconditional cd chain in the protected-branch push check)\n- endavis/pyproject-template#1312 (fix: judge every git merge in a command in the protected-branch merge check)\n- endavis/pyproject-template#1314 (fix: ship a placeholder-free CHANGELOG.md)\n- endavis/pyproject-template#1317 (fix: reset CHANGELOG.md to an empty Unreleased when configuring a project)\n- endavis/pyproject-template#1318 (fix: skip the root CHANGELOG.md in the documented-path and link tests)\n- endavis/pyproject-template#1320 (fix: append a heredoc hint when a data heredoc body alone trips a hook block)\n- endavis/pyproject-template#1322 (chore: print test durations in CI and build the worktree test repo once)\n- endavis/pyproject-template#1326 (fix: bump virtualenv in uv.lock past PYSEC-2026-4402)\n- endavis/pyproject-template#1324 (chore: load the dangerous-command hook once per test module)\n- endavis/pyproject-template#1328 (docs: point implement-issue at the branch-update procedure and scope the --force rule)\n- endavis/pyproject-template#1331 (chore: add timeouts, JUnit artifacts, a run summary and cache logging to CI jobs)\n- endavis/pyproject-template#1332 (feat: add a ci-triage skill and a doit ci_timings helper)\n- endavis/pyproject-template#1338 (chore: run Dependabot at 00:01 UTC Monday instead of 09:00)\n- endavis/pyproject-template#1345 (fix: size doit test xdist workers from usable CPUs, not -n auto)\n- endavis/pyproject-template#1346 (fix: let doit cleanup remove read-only files on Windows)\n- endavis/pyproject-template#1347 (docs: template-sync guidance on minor vs major dependency bumps)\n- endavis/pyproject-template#1348 (fix: catch a malformed JUnit artifact in doit ci_timings)\n- endavis/pyproject-template#1349 (fix: let the coverage job in ci.yml need jobs besides setup)\n- endavis/pyproject-template#1350 (feat: divide doit test's xdist workers among the user's live test runs)\n\nProject-specific choices (see the sync plan on #144):\n- pyproject.toml keeps dependencies = [] and rich as a dev dependency; upstream\n  dev-dependency floors adopted and uv.lock regenerated (no locked package moved)\n- workflows keep the pydatatracker import and the benchmark --ignore line\n- Codecov upload is now opt-in (CODECOV_ENABLED) and stays off here\n- CHANGELOG.md, README.md and pre-existing local divergence left as-is\n- template sync point recorded as c4149966d925c414245eef2a2452df40a43188e5\n\nAddresses #144\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdZnEBqCm2hokiogHD\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T18:15:00Z",
          "tree_id": "c09f6ef5e69d9e1ebfe94206c157305fc9f38eb4",
          "url": "https://github.com/endavis/pydatatracker/commit/4c26fdd820d971735537c750a1df512669ac31ff"
        },
        "date": 1796062563259,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 671.5475092754931,
            "unit": "iter/sec",
            "range": "stddev: 0.00006374662555250786",
            "extra": "mean: 1.4890979211267743 msec\nrounds: 710"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 159.75034918708394,
            "unit": "iter/sec",
            "range": "stddev: 0.0003419907494393604",
            "extra": "mean: 6.259767224852185 msec\nrounds: 169"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 677.0973139721717,
            "unit": "iter/sec",
            "range": "stddev: 0.000039923706966329855",
            "extra": "mean: 1.4768925815604392 msec\nrounds: 705"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 716.4767693825158,
            "unit": "iter/sec",
            "range": "stddev: 0.00006354496172506749",
            "extra": "mean: 1.3957186649077737 msec\nrounds: 758"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 711.878004272332,
            "unit": "iter/sec",
            "range": "stddev: 0.000018278564021308608",
            "extra": "mean: 1.404735072580562 msec\nrounds: 744"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 111876.845957458,
            "unit": "iter/sec",
            "range": "stddev: 8.477374994940393e-7",
            "extra": "mean: 8.938400000838934 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 47837.505563743296,
            "unit": "iter/sec",
            "range": "stddev: 0.00001170078939104146",
            "extra": "mean: 20.904099998849308 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 23531.718795960227,
            "unit": "iter/sec",
            "range": "stddev: 0.00000899608288340929",
            "extra": "mean: 42.49583333333362 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 82870.86785789697,
            "unit": "iter/sec",
            "range": "stddev: 0.000005168387686925834",
            "extra": "mean: 12.066966665713608 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 55110.689819510335,
            "unit": "iter/sec",
            "range": "stddev: 0.000006377425553703087",
            "extra": "mean: 18.145300000327325 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 30418.744436042416,
            "unit": "iter/sec",
            "range": "stddev: 0.000003885020345409405",
            "extra": "mean: 32.8744666665178 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 87910.02702530072,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035893160325278042",
            "extra": "mean: 11.375266665680783 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 49354.6062647293,
            "unit": "iter/sec",
            "range": "stddev: 0.000011029423465995333",
            "extra": "mean: 20.261533333609805 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 35630.93477700069,
            "unit": "iter/sec",
            "range": "stddev: 0.000004270416208240955",
            "extra": "mean: 28.065500000451493 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 23325.262299431633,
            "unit": "iter/sec",
            "range": "stddev: 0.000003734712509409835",
            "extra": "mean: 42.87197233466339 usec\nrounds: 25447"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 101333.44682647292,
            "unit": "iter/sec",
            "range": "stddev: 0.000002271811435391412",
            "extra": "mean: 9.868410000031247 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 73289.2170750194,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016562576048562166",
            "extra": "mean: 13.64457201086474 usec\nrounds: 80717"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bc0df2a235db99cf39023f705e768201ba15dc88",
          "message": "fix: bump filelock to 4.3.3 to clear pip-audit failures (merges PR #153, addresses #152)\n\npip-audit reported 30 known vulnerabilities in filelock 4.2.4, fixed in\n4.3.0, failing the audit step of doit check. filelock is a transitive\ndev/security dependency only; the lock moves via\n`uv lock --upgrade-package filelock` with no pyproject.toml change.\n\nAddresses #152\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdPV742wRyXDEH8Zd1\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-07T19:11:22Z",
          "tree_id": "c60acd73ce849467098d12a26b0a5c3aa43ca8eb",
          "url": "https://github.com/endavis/pydatatracker/commit/bc0df2a235db99cf39023f705e768201ba15dc88"
        },
        "date": 1796670737603,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 750.0191979681998,
            "unit": "iter/sec",
            "range": "stddev: 0.000021623611672152635",
            "extra": "mean: 1.333299204485695 msec\nrounds: 758"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 188.19903949137858,
            "unit": "iter/sec",
            "range": "stddev: 0.00007400103095642194",
            "extra": "mean: 5.313523398964053 msec\nrounds: 193"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 741.1065105499441,
            "unit": "iter/sec",
            "range": "stddev: 0.000036632070270644776",
            "extra": "mean: 1.3493337135278192 msec\nrounds: 754"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 807.8547876358209,
            "unit": "iter/sec",
            "range": "stddev: 0.000024101195500733578",
            "extra": "mean: 1.2378462259615868 msec\nrounds: 832"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 781.5975241043237,
            "unit": "iter/sec",
            "range": "stddev: 0.000039253322297513126",
            "extra": "mean: 1.2794308696742047 msec\nrounds: 798"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 129332.64355884564,
            "unit": "iter/sec",
            "range": "stddev: 0.00000149849029786584",
            "extra": "mean: 7.732000000023239 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 85817.26643270801,
            "unit": "iter/sec",
            "range": "stddev: 0.000004274740567418776",
            "extra": "mean: 11.652666666842984 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 37304.61706892032,
            "unit": "iter/sec",
            "range": "stddev: 0.000006341637416984979",
            "extra": "mean: 26.806333332748032 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 100087.74359604574,
            "unit": "iter/sec",
            "range": "stddev: 0.000004278704966119379",
            "extra": "mean: 9.99123333258467 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 46022.01079283317,
            "unit": "iter/sec",
            "range": "stddev: 0.00001082217243716543",
            "extra": "mean: 21.728733333740518 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 42252.4499404569,
            "unit": "iter/sec",
            "range": "stddev: 0.000003810585627089771",
            "extra": "mean: 23.667266665228226 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 85656.52874342997,
            "unit": "iter/sec",
            "range": "stddev: 0.000006414225078055658",
            "extra": "mean: 11.674533332950432 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 69043.76684810233,
            "unit": "iter/sec",
            "range": "stddev: 0.000002991413178957866",
            "extra": "mean: 14.483566665764632 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 52581.39600310652,
            "unit": "iter/sec",
            "range": "stddev: 0.000003607665552250119",
            "extra": "mean: 19.018133332574887 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26581.82170638275,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026730913980511695",
            "extra": "mean: 37.61969405429737 usec\nrounds: 27482"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 125031.49230030332,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018928189008025481",
            "extra": "mean: 7.997985000436358 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 83648.012562061,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010279623896802845",
            "extra": "mean: 11.954856659123486 usec\nrounds: 86528"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "eb120f74ab51f7171c7650fd8d6ce5dab0ef42dc",
          "message": "chore: synchronize with pyproject-template cff4fcb (merges PR #156, addresses #154)\n\nSyncs the following template improvements (c414996...cff4fcb):\n- endavis/pyproject-template#1353 (feat: keep one issue listing the mutants that survive the weekly mutation run)\n- endavis/pyproject-template#1355 (chore: bump filelock to 4.3.3 so doit audit passes)\n- endavis/pyproject-template#1359 (test: cover StructuredFileFormatter extra_fields so its mutants die)\n- endavis/pyproject-template#1360 (fix: type-check shipped tests where tests/ is a package)\n- endavis/pyproject-template#1364 (chore: give each ecosystem's dependabot catch-all group a distinct name)\n- endavis/pyproject-template#1365 (chore(deps): bump astral-sh/setup-uv from 10.4.0 to 10.4.2)\n- endavis/pyproject-template#1366 (chore(deps): bump the uv-minor-and-patch group with 4 updates)\n- endavis/pyproject-template#1368 (docs: document the Actions event policy the dependabot workflows need)\n- endavis/pyproject-template#1371 (feat: add doit repo_actions_policy and run it during repo setup)\n- endavis/pyproject-template#1372 (refactor: rename doit tasks so the first word names what they act on)\n- endavis/pyproject-template#1374 (docs: fix nonexistent doit tasks in the development guide)\n\nEvery doit task is renamed to <target>_<action> with no aliases\n(ADR-9033): check -> code_check, test -> code_test, issue -> issue_create,\npr -> pr_create, benchmark -> benchmark_run, and so on. This changes dev\ntooling only, not the pydatatracker package API. The project's own\ncallers (README.md, docs/usage/performance.md,\ntests/benchmarks/test_bench_vs_stdlib.py, a pyproject.toml comment) are\nupdated to the new names.\n\nDependency floors rise to pyproject-fmt 2.31.3, commitizen 4.20.1,\nmutmut 3.9.0 and hypothesis 6.170.26 (minor/patch only), superseding\ndependabot PRs #150 and #151.\n\nRecords cff4fcba9394015b8f92593537a60a5c918b05b1 as the sync point.\n\nAddresses #154\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sdPV742wRyXDEH8Zd1\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-07T20:09:43Z",
          "tree_id": "d548354a045916338e59a0fa86e1a996e2ceba6f",
          "url": "https://github.com/endavis/pydatatracker/commit/eb120f74ab51f7171c7650fd8d6ce5dab0ef42dc"
        },
        "date": 1796674243019,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 529.0768122367067,
            "unit": "iter/sec",
            "range": "stddev: 0.00026227345215123837",
            "extra": "mean: 1.8900847228069488 msec\nrounds: 570"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 154.96650620696505,
            "unit": "iter/sec",
            "range": "stddev: 0.00008544279271426726",
            "extra": "mean: 6.453007327044292 msec\nrounds: 159"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 554.5399667010793,
            "unit": "iter/sec",
            "range": "stddev: 0.00009392517991789108",
            "extra": "mean: 1.8032965341505183 msec\nrounds: 571"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 594.7268592826348,
            "unit": "iter/sec",
            "range": "stddev: 0.00007697112210017758",
            "extra": "mean: 1.6814441527093793 msec\nrounds: 609"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 592.093235599659,
            "unit": "iter/sec",
            "range": "stddev: 0.00008877351803241605",
            "extra": "mean: 1.688923196339546 msec\nrounds: 601"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 88202.34794803656,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011000689223152093",
            "extra": "mean: 11.337566666469456 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 59866.01984345029,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021176221293570324",
            "extra": "mean: 16.70396666781926 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26192.295099855495,
            "unit": "iter/sec",
            "range": "stddev: 0.000014073933528623526",
            "extra": "mean: 38.179166666670504 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 66903.95268073537,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030229727589564215",
            "extra": "mean: 14.94680000106996 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 38501.76787359504,
            "unit": "iter/sec",
            "range": "stddev: 0.000006310397418784448",
            "extra": "mean: 25.972833332824997 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 25103.63617863077,
            "unit": "iter/sec",
            "range": "stddev: 0.000015393450673216116",
            "extra": "mean: 39.83486666570002 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 57215.54813434299,
            "unit": "iter/sec",
            "range": "stddev: 0.000008413681746383124",
            "extra": "mean: 17.47776666671067 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 32927.15854026739,
            "unit": "iter/sec",
            "range": "stddev: 0.000011979274276384346",
            "extra": "mean: 30.370066666307594 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 26090.58651662517,
            "unit": "iter/sec",
            "range": "stddev: 0.000014208131285151457",
            "extra": "mean: 38.32799999964701 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17669.15217731209,
            "unit": "iter/sec",
            "range": "stddev: 0.000004755001778108666",
            "extra": "mean: 56.59581116087961 usec\nrounds: 18529"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 70613.76424662491,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028269258186656627",
            "extra": "mean: 14.161545000028752 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 60814.390343741354,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019842003373670205",
            "extra": "mean: 16.44347652500826 usec\nrounds: 63344"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f5bd8cbbfa57193c7d793acc8a54d77fca1c4be8",
          "message": "chore(deps): bump pip-licenses from 5.5.5 to 6.0.1 (merges PR #162)\n\nBumps [pip-licenses](https://github.com/raimon49/pip-licenses) from 5.5.5 to 6.0.1.\n- [Release notes](https://github.com/raimon49/pip-licenses/releases)\n- [Changelog](https://github.com/raimon49/pip-licenses/blob/master/CHANGELOG.md)\n- [Commits](https://github.com/raimon49/pip-licenses/compare/v-5.5.5...v-6.0.1)\n\n---\nupdated-dependencies:\n- dependency-name: pip-licenses\n  dependency-version: 6.0.1\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-12-14T13:42:41Z",
          "tree_id": "0b6f7018c9a62da2f11d6018067245ea1eaa3af1",
          "url": "https://github.com/endavis/pydatatracker/commit/f5bd8cbbfa57193c7d793acc8a54d77fca1c4be8"
        },
        "date": 1797255814376,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 1165.4142185140197,
            "unit": "iter/sec",
            "range": "stddev: 0.000023542859012444048",
            "extra": "mean: 858.0640120171745 usec\nrounds: 1165"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 296.9069700663123,
            "unit": "iter/sec",
            "range": "stddev: 0.0001389370697722527",
            "extra": "mean: 3.3680583509934316 msec\nrounds: 302"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 1132.6898466789773,
            "unit": "iter/sec",
            "range": "stddev: 0.00004148691094627519",
            "extra": "mean: 882.8542102076564 usec\nrounds: 1156"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 1175.8031767026257,
            "unit": "iter/sec",
            "range": "stddev: 0.000056767687410411",
            "extra": "mean: 850.4824785423349 usec\nrounds: 1235"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1169.2921871495917,
            "unit": "iter/sec",
            "range": "stddev: 0.000028123147828355495",
            "extra": "mean: 855.2182345780666 usec\nrounds: 1232"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 211409.04120773482,
            "unit": "iter/sec",
            "range": "stddev: 4.542038957145486e-7",
            "extra": "mean: 4.730166667836026 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 130389.42975467697,
            "unit": "iter/sec",
            "range": "stddev: 7.332317846373286e-7",
            "extra": "mean: 7.6693333338558505 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 79404.57159408624,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036811436089276036",
            "extra": "mean: 12.593733332029919 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 173572.94113105012,
            "unit": "iter/sec",
            "range": "stddev: 0.000002761907449433487",
            "extra": "mean: 5.761266666818679 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 125484.15972765694,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020757650312659315",
            "extra": "mean: 7.9691333326081795 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 105473.36445411624,
            "unit": "iter/sec",
            "range": "stddev: 0.000002187638246072777",
            "extra": "mean: 9.481066667168156 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 172125.92732800174,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028499229290187047",
            "extra": "mean: 5.809700000014573 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 125370.88887791366,
            "unit": "iter/sec",
            "range": "stddev: 0.000001836913872949628",
            "extra": "mean: 7.97633333344076 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 107160.07930258148,
            "unit": "iter/sec",
            "range": "stddev: 0.000002087749754244584",
            "extra": "mean: 9.331833332974307 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 39791.519173912755,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012080633302896485",
            "extra": "mean: 25.130983203466084 usec\nrounds: 41199"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 183644.94820207584,
            "unit": "iter/sec",
            "range": "stddev: 0.000001174810390691308",
            "extra": "mean: 5.445290000025693 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 117244.72462068868,
            "unit": "iter/sec",
            "range": "stddev: 7.305413129105773e-7",
            "extra": "mean: 8.529168397428629 usec\nrounds: 122971"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d96a4206629c8061d9c4b68d6ac7c72b21bac981",
          "message": "chore: synchronize with pyproject-template a9a9373 (merges PR #165, addresses #164)\n\nSyncs the following template improvements:\n- endavis/pyproject-template#1388 (--print-template for doit issue_create and pr_create)\n- endavis/pyproject-template#1389 (create-issue skill)\n- endavis/pyproject-template#1390 (create-pr skill extracted from implement-issue)\n- endavis/pyproject-template#1392 (drop raw gh issue example from CONTRIBUTING.md)\n- endavis/pyproject-template#1393 (per-test click context isolation in conftest)\n- endavis/pyproject-template#1394 (block name-based and broadcast process kills)\n- endavis/pyproject-template#1395 (full-matrix label tests every version on every OS)\n- endavis/pyproject-template#1396 (doit task rename consumer note)\n- endavis/pyproject-template#1397 (project-declared doit naming targets)\n- endavis/pyproject-template#1378, #1379, #1380, #1381, #1383 (dependency floors)\n\nAddresses #164\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T15:46:28Z",
          "tree_id": "b256b850d5787787873ba16fd536c8a26a65593f",
          "url": "https://github.com/endavis/pydatatracker/commit/d96a4206629c8061d9c4b68d6ac7c72b21bac981"
        },
        "date": 1797436047754,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 600.2510017018969,
            "unit": "iter/sec",
            "range": "stddev: 0.00004107811224348406",
            "extra": "mean: 1.6659697312702373 msec\nrounds: 614"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 159.02282226929853,
            "unit": "iter/sec",
            "range": "stddev: 0.00012608020179998895",
            "extra": "mean: 6.288405561728376 msec\nrounds: 162"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 596.118694485673,
            "unit": "iter/sec",
            "range": "stddev: 0.00012704840115263563",
            "extra": "mean: 1.6775182681744158 msec\nrounds: 619"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 657.6006135040525,
            "unit": "iter/sec",
            "range": "stddev: 0.00003555944588399242",
            "extra": "mean: 1.5206798464974935 msec\nrounds: 671"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 645.9918614965311,
            "unit": "iter/sec",
            "range": "stddev: 0.00002431731298161926",
            "extra": "mean: 1.5480071183611495 msec\nrounds: 659"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 104982.83529835317,
            "unit": "iter/sec",
            "range": "stddev: 0.000001373027172777728",
            "extra": "mean: 9.525366667399265 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 50536.784882776534,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025700398725540643",
            "extra": "mean: 19.787566666925237 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 22977.712384668393,
            "unit": "iter/sec",
            "range": "stddev: 0.000011072136668492131",
            "extra": "mean: 43.52043333379167 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 81516.64433700462,
            "unit": "iter/sec",
            "range": "stddev: 0.000003394791108297017",
            "extra": "mean: 12.267433333808716 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 34670.49737096953,
            "unit": "iter/sec",
            "range": "stddev: 0.000004508489705177866",
            "extra": "mean: 28.8429666670235 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 17955.255503427008,
            "unit": "iter/sec",
            "range": "stddev: 0.00001116968194166474",
            "extra": "mean: 55.69399999956204 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 86052.59534169431,
            "unit": "iter/sec",
            "range": "stddev: 0.000003427316426647078",
            "extra": "mean: 11.620800000618678 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 40167.95561097213,
            "unit": "iter/sec",
            "range": "stddev: 0.000006197226352000033",
            "extra": "mean: 24.895466667137118 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 20001.893512268,
            "unit": "iter/sec",
            "range": "stddev: 0.000010506059890363486",
            "extra": "mean: 49.99526666746116 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 19765.502934927215,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031491083927412224",
            "extra": "mean: 50.593197820072696 usec\nrounds: 20918"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 79471.45127013173,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035961221346123364",
            "extra": "mean: 12.583135000276968 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 67499.78961284121,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015434829914136195",
            "extra": "mean: 14.814860990466839 usec\nrounds: 71139"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fb2035d366b9254e6fec18eb0eaf11e4941b921c",
          "message": "test: kill surviving mutants in observer helpers and ChangeLogEntry ordering (merges PR #171, addresses #166)\n\nAdd tests/test_observer_helpers.py covering ChangeCollector (defaults,\ninit-event filtering, ordering, last, filtered, capacity, clear, len,\nbool, iter), the filtered_observer factory and FilteredObserver defaults,\n_resolve_callable (direct and through build_observer_from_config),\nChangeLogEntry.__lt__ and add_to_ignore_in_stack. Register the file in\nthe mutmut test selection and drop the pragma: no cover markers on\nChangeCollector methods that are now tested.\n\nA local mutmut run over the 64 mutants in these functions kills all 64.\n\nAddresses #166\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T16:14:04Z",
          "tree_id": "5365028ad750551ef6b7a00c3d8be9cb87288f6b",
          "url": "https://github.com/endavis/pydatatracker/commit/fb2035d366b9254e6fec18eb0eaf11e4941b921c"
        },
        "date": 1797437705848,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 908.765091192619,
            "unit": "iter/sec",
            "range": "stddev: 0.0000178192244299328",
            "extra": "mean: 1.1003943810029595 msec\nrounds: 937"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 229.4691655225773,
            "unit": "iter/sec",
            "range": "stddev: 0.00006662582723955074",
            "extra": "mean: 4.357883978540946 msec\nrounds: 233"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 911.6512232188659,
            "unit": "iter/sec",
            "range": "stddev: 0.00001904595812886055",
            "extra": "mean: 1.0969107203840427 msec\nrounds: 937"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 928.6575868078202,
            "unit": "iter/sec",
            "range": "stddev: 0.000028971347343380604",
            "extra": "mean: 1.0768231630319343 msec\nrounds: 963"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 918.657270749666,
            "unit": "iter/sec",
            "range": "stddev: 0.00002172633365652354",
            "extra": "mean: 1.0885452407990575 msec\nrounds: 951"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 148705.51849474557,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020301081491982875",
            "extra": "mean: 6.724699998509702 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 68392.43578732018,
            "unit": "iter/sec",
            "range": "stddev: 0.000004256478886025242",
            "extra": "mean: 14.621500001984108 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 27884.824520252885,
            "unit": "iter/sec",
            "range": "stddev: 0.000008031550724528501",
            "extra": "mean: 35.861800000702715 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 119212.24552088436,
            "unit": "iter/sec",
            "range": "stddev: 0.000003242778528544743",
            "extra": "mean: 8.388399997253753 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 71991.30343945524,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026812095532020035",
            "extra": "mean: 13.89056666880606 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 37671.16837198978,
            "unit": "iter/sec",
            "range": "stddev: 0.000004065312424613985",
            "extra": "mean: 26.545499999504802 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 118938.59196927378,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028664653961835286",
            "extra": "mean: 8.407700002521779 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 29625.29921553168,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028052675819994723",
            "extra": "mean: 33.75493333332239 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 15408.225527210081,
            "unit": "iter/sec",
            "range": "stddev: 0.000004898324201239538",
            "extra": "mean: 64.90039999960118 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 31517.844850976577,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028437372440783637",
            "extra": "mean: 31.72805769963726 usec\nrounds: 34333"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 132634.79012481886,
            "unit": "iter/sec",
            "range": "stddev: 0.00000244512266058311",
            "extra": "mean: 7.539499998898691 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 100135.22798686652,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012359806530901795",
            "extra": "mean: 9.986495463226563 usec\nrounds: 109770"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "27adc6d9c7fe799a2018b19d6fe899215b60a525",
          "message": "test: kill surviving mutants in TrackBase core tracking logic (merges PR #173, addresses #167)\n\nAdd behavior tests for pydatatracker.types._trackbase covering the\ndecorators (applied inside test bodies so mutmut credits them), change\nentry defaults, observer registration and pruning, copy state, link and\ncycle handling, premerge outcomes, a lock-swap harness for the link\nretry paths, the uuid tree and record_change.\n\nA targeted mutmut run over the 155 survivors listed in #167 kills 103.\nThe other 52 are the 51 equivalent mutants recorded in the PR with their\nreasons, plus _ObserverRef.__init__ mutmut_6, which exposes the bug\nfiled as #172 and is left untested here.\n\nAddresses #167\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T16:41:49Z",
          "tree_id": "3809704e31ba57580c1717cfdf3071aeb118730e",
          "url": "https://github.com/endavis/pydatatracker/commit/27adc6d9c7fe799a2018b19d6fe899215b60a525"
        },
        "date": 1797439368183,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 757.1309862144274,
            "unit": "iter/sec",
            "range": "stddev: 0.00010889760128498174",
            "extra": "mean: 1.320775424870525 msec\nrounds: 772"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 192.19979070074302,
            "unit": "iter/sec",
            "range": "stddev: 0.00016224294201126437",
            "extra": "mean: 5.202919297435708 msec\nrounds: 195"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 748.8490379684274,
            "unit": "iter/sec",
            "range": "stddev: 0.00013375644475918804",
            "extra": "mean: 1.335382632944187 msec\nrounds: 771"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 813.6380153348008,
            "unit": "iter/sec",
            "range": "stddev: 0.00006928077307949238",
            "extra": "mean: 1.2290477843375027 msec\nrounds: 830"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 803.035397757689,
            "unit": "iter/sec",
            "range": "stddev: 0.00007522525310930435",
            "extra": "mean: 1.2452751183724828 msec\nrounds: 811"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 139278.3524151682,
            "unit": "iter/sec",
            "range": "stddev: 3.602618521283249e-7",
            "extra": "mean: 7.179866667428314 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 90373.42298276548,
            "unit": "iter/sec",
            "range": "stddev: 0.000001197625046847426",
            "extra": "mean: 11.065200000122863 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 27307.432536482804,
            "unit": "iter/sec",
            "range": "stddev: 0.000010239601904515544",
            "extra": "mean: 36.62006666734404 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 102293.76725174645,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031987497518019773",
            "extra": "mean: 9.775766665616933 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 49376.0513001041,
            "unit": "iter/sec",
            "range": "stddev: 0.000004151407071760369",
            "extra": "mean: 20.25273333264484 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 41839.25358747587,
            "unit": "iter/sec",
            "range": "stddev: 0.000003667938752619484",
            "extra": "mean: 23.901000000137174 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 113584.73421297243,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029623019125074373",
            "extra": "mean: 8.803999999903075 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 54539.70308638832,
            "unit": "iter/sec",
            "range": "stddev: 0.000004550711910004402",
            "extra": "mean: 18.335266666487843 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 35953.76345992305,
            "unit": "iter/sec",
            "range": "stddev: 0.0000045911505325680905",
            "extra": "mean: 27.81350000020666 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26978.546322742546,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023672380801304253",
            "extra": "mean: 37.06648935183782 usec\nrounds: 28033"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 127015.09447389212,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015250632027829864",
            "extra": "mean: 7.873079999995979 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 85327.33970796702,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011751550416693835",
            "extra": "mean: 11.719573157003392 usec\nrounds: 88850"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "540dec1e2d63273640f438b2febc8fc6a60f7b6f",
          "message": "test: kill surviving mutants in config-driven observer construction (merges PR #174, addresses #168)\n\nAdd behavior tests for build_observer_from_config (every observer and\nexporter kind, with and without optional options, and the unknown-type\nerror), logging_observer, json_file_observer, async_queue_observer,\nMetricsObserver, telemetry_observer (default Counter through a fake\nprometheus_client module, and the missing-package error) and\nload_observers_from_json. Expected errors are matched on their full\nmessage.\n\nRe-measured before the change: 114 mutants survived in these functions\n(the issue's 129 predates #171). A targeted mutmut run over those 114\nkills 109; the other 5 are equivalent encoding mutants recorded in the PR.\n\nAddresses #168\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T16:54:56Z",
          "tree_id": "b11fadf7a06beb956e78f68738c2363b789f3d09",
          "url": "https://github.com/endavis/pydatatracker/commit/540dec1e2d63273640f438b2febc8fc6a60f7b6f"
        },
        "date": 1797440149397,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 680.4429092515834,
            "unit": "iter/sec",
            "range": "stddev: 0.00007840072648447121",
            "extra": "mean: 1.4696310100429972 msec\nrounds: 697"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 164.6329325321101,
            "unit": "iter/sec",
            "range": "stddev: 0.00011751453142950408",
            "extra": "mean: 6.07411885714275 msec\nrounds: 168"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 680.4670192490867,
            "unit": "iter/sec",
            "range": "stddev: 0.00005009832425531884",
            "extra": "mean: 1.4695789387464016 msec\nrounds: 702"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 723.8877797089657,
            "unit": "iter/sec",
            "range": "stddev: 0.00008341132275187895",
            "extra": "mean: 1.3814295917552903 msec\nrounds: 752"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 731.8193928480853,
            "unit": "iter/sec",
            "range": "stddev: 0.00003607639782781143",
            "extra": "mean: 1.3664573660834716 msec\nrounds: 743"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 113367.54513770738,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010466079440615798",
            "extra": "mean: 8.820866666781058 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 57185.88270993193,
            "unit": "iter/sec",
            "range": "stddev: 0.0000047169723917790164",
            "extra": "mean: 17.486833333890672 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 24155.639617450386,
            "unit": "iter/sec",
            "range": "stddev: 0.000009166178515032085",
            "extra": "mean: 41.39819999953905 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 79857.74673754798,
            "unit": "iter/sec",
            "range": "stddev: 0.000004690684995180677",
            "extra": "mean: 12.522266666081805 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 41211.734902646815,
            "unit": "iter/sec",
            "range": "stddev: 0.000008393947868588523",
            "extra": "mean: 24.264933334213385 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 25892.447949949274,
            "unit": "iter/sec",
            "range": "stddev: 0.00000680332342273204",
            "extra": "mean: 38.621299999637884 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 90041.68931316875,
            "unit": "iter/sec",
            "range": "stddev: 0.000003845478676128531",
            "extra": "mean: 11.105966665307202 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 44700.12918115215,
            "unit": "iter/sec",
            "range": "stddev: 0.000008398023697301757",
            "extra": "mean: 22.37130000111165 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 25964.157346381835,
            "unit": "iter/sec",
            "range": "stddev: 0.000009657224640140783",
            "extra": "mean: 38.514633333145795 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 23482.887330672813,
            "unit": "iter/sec",
            "range": "stddev: 0.000004203219797011356",
            "extra": "mean: 42.58420124912931 usec\nrounds: 25138"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 96574.78220027011,
            "unit": "iter/sec",
            "range": "stddev: 0.000003593100349178501",
            "extra": "mean: 10.35466999994128 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 73902.63220083996,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015712097852540037",
            "extra": "mean: 13.53131776527757 usec\nrounds: 79008"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "179ed26bc03377287a1a9898007395e688093539",
          "message": "test: kill surviving mutants in ChangeLogEntry formatting (merges PR #175, addresses #169)\n\nAdd tests/test_changelog_format.py. format_detailed is checked against\none exact, ordered expected output built from an entry whose uuid,\ntimestamp, tree and stack are pinned, so a dropped, renamed or\nreordered field fails. Focused tests cover the branches that fixture\ncannot reach: default arguments, a tree root without location, stack\ntruncation at 40 lines, and the format_data width, line-limit and\nNone/empty filters. Also covers fix_header, get_stack depth,\nfind_relevant_actor without frames, __eq__/__hash__ and to_dict.\nRegister the file in the mutmut test selection.\n\nRe-measured before the change: 125 mutants survived in these functions\n(the issue's 134 predates #171, #173 and #174). A targeted mutmut run\nover those 125 kills 121; the other 4 are equivalent and recorded in\nthe PR.\n\nAddresses #169\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T17:20:03Z",
          "tree_id": "09fc3c06690d593adab758c5adfb289b4633a8c3",
          "url": "https://github.com/endavis/pydatatracker/commit/179ed26bc03377287a1a9898007395e688093539"
        },
        "date": 1797441660868,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 596.6071562472433,
            "unit": "iter/sec",
            "range": "stddev: 0.00004076688845758142",
            "extra": "mean: 1.676144829187373 msec\nrounds: 603"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 142.4816516292503,
            "unit": "iter/sec",
            "range": "stddev: 0.00011938028270774301",
            "extra": "mean: 7.018447558441331 msec\nrounds: 154"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 583.3919669361082,
            "unit": "iter/sec",
            "range": "stddev: 0.0000917059814538688",
            "extra": "mean: 1.7141134206078599 msec\nrounds: 592"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 631.856353002121,
            "unit": "iter/sec",
            "range": "stddev: 0.000045851399535299666",
            "extra": "mean: 1.582638198142234 msec\nrounds: 646"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 629.6128273950414,
            "unit": "iter/sec",
            "range": "stddev: 0.00006520481922061721",
            "extra": "mean: 1.5882776787401196 msec\nrounds: 635"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 108587.06509164753,
            "unit": "iter/sec",
            "range": "stddev: 5.593770800338824e-7",
            "extra": "mean: 9.20920000145505 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 67235.62950397399,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037913832517458656",
            "extra": "mean: 14.87306666684655 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31463.525908173087,
            "unit": "iter/sec",
            "range": "stddev: 0.000008847363087673936",
            "extra": "mean: 31.78283333274597 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 86800.03008772411,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032787396750819793",
            "extra": "mean: 11.520733333725275 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 47047.532122876866,
            "unit": "iter/sec",
            "range": "stddev: 0.000004996034428992843",
            "extra": "mean: 21.25509999946947 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 31126.143885932877,
            "unit": "iter/sec",
            "range": "stddev: 0.0000064995147248213",
            "extra": "mean: 32.12733333318359 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 85225.0936756715,
            "unit": "iter/sec",
            "range": "stddev: 0.000003697059385949391",
            "extra": "mean: 11.733633333458709 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 48513.15272345503,
            "unit": "iter/sec",
            "range": "stddev: 0.000004565090477695326",
            "extra": "mean: 20.612966667007036 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 38547.03380620655,
            "unit": "iter/sec",
            "range": "stddev: 0.000005039625521512508",
            "extra": "mean: 25.942333333025168 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 21223.835058721437,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028693012068745443",
            "extra": "mean: 47.11683808478683 usec\nrounds: 21888"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 99070.37315233557,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015598543605574003",
            "extra": "mean: 10.093835000120066 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 66615.66055630003,
            "unit": "iter/sec",
            "range": "stddev: 0.000001344355129802956",
            "extra": "mean: 15.011485162034129 usec\nrounds: 69585"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "97c4fa102a031e26f56fc6a1df6f9888ba7db2fa",
          "message": "test: kill surviving mutants in TrackedAttr, exporters and containers (merges PR #176, addresses #170)\n\nAdd behavior tests for the S3, Kafka and JsonLines exporters (exact\nkeys, payloads, default and normalized prefixes, nested parent\ndirectories), constructor options (default and explicit\ntracking_location, the reserved-key message, the __init_subclass__\nrecord-init rule), first-index and first-key relocation of a shared\nchild in TrackedList, TrackedDict and TrackedAttr, the slice-assignment\nchange entry, and TrackedAttr's update and start-monitoring entries,\nlocking, unlocking and uuid tree rendering.\n\nRe-measured before the change: 89 mutants survived in these modules\n(the issue's 101 predates #171 to #175). A mutmut run over those 89\nkills 67; the other 22 are equivalent and recorded in the PR.\n\nAddresses #170\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T17:38:00Z",
          "tree_id": "9c06e9d8cde805ee3d92bdaecb9fddd25a710271",
          "url": "https://github.com/endavis/pydatatracker/commit/97c4fa102a031e26f56fc6a1df6f9888ba7db2fa"
        },
        "date": 1797442735226,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 560.766470830239,
            "unit": "iter/sec",
            "range": "stddev: 0.000030890661066866426",
            "extra": "mean: 1.7832735229684058 msec\nrounds: 566"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 153.18419443104528,
            "unit": "iter/sec",
            "range": "stddev: 0.00011249254500785222",
            "extra": "mean: 6.528088643310668 msec\nrounds: 157"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 542.4176534407586,
            "unit": "iter/sec",
            "range": "stddev: 0.0002510648835424094",
            "extra": "mean: 1.8435978137079885 msec\nrounds: 569"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 598.9029820325873,
            "unit": "iter/sec",
            "range": "stddev: 0.000055567259402326176",
            "extra": "mean: 1.669719520524258 msec\nrounds: 609"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 592.4527575315947,
            "unit": "iter/sec",
            "range": "stddev: 0.00003595875153365287",
            "extra": "mean: 1.687898296172031 msec\nrounds: 601"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 88942.91347114003,
            "unit": "iter/sec",
            "range": "stddev: 9.284808509143636e-7",
            "extra": "mean: 11.24316666694843 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 64564.865086594895,
            "unit": "iter/sec",
            "range": "stddev: 0.000001948927596316987",
            "extra": "mean: 15.488300001228101 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 36939.94426493574,
            "unit": "iter/sec",
            "range": "stddev: 0.000008193086046674254",
            "extra": "mean: 27.07096667033208 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 61178.66821517138,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035263929489896823",
            "extra": "mean: 16.3455666684816 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 46123.688341243775,
            "unit": "iter/sec",
            "range": "stddev: 0.000003918625677515682",
            "extra": "mean: 21.680833341027515 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 33474.745539611016,
            "unit": "iter/sec",
            "range": "stddev: 0.000006696370389705406",
            "extra": "mean: 29.873266663571485 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 65530.22691647486,
            "unit": "iter/sec",
            "range": "stddev: 0.0000039363534094261",
            "extra": "mean: 15.260133331670051 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 48500.133360675274,
            "unit": "iter/sec",
            "range": "stddev: 0.0000041545976515219545",
            "extra": "mean: 20.618500006245693 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 42935.162178472696,
            "unit": "iter/sec",
            "range": "stddev: 0.000003420878911326665",
            "extra": "mean: 23.29093333438929 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17470.12369455745,
            "unit": "iter/sec",
            "range": "stddev: 0.0000070748718865725355",
            "extra": "mean: 57.240579258836895 usec\nrounds: 18244"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 70177.53161587146,
            "unit": "iter/sec",
            "range": "stddev: 0.000003678486521059728",
            "extra": "mean: 14.249574998927983 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 60348.292407802146,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016750042319655954",
            "extra": "mean: 16.5704771436203 usec\nrounds: 62696"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7baa785e2cee9a74c815a92ee28e0bd3e2555ff5",
          "message": "fix: keep weakly registered builtin bound-method observers alive (merges PR #177, addresses #172)\n\nA builtin bound method such as items.append has __self__ but no\n__func__, so _ObserverRef sent it to weakref.ref. The bound-method\nobject is a temporary, so the reference died at once and an observer\nregistered with weak=True was silently never called.\n\nHold such a method as a weak reference to its owner plus the method\nname, looked up at call time (_BuiltinMethodRef). An owner that cannot\nbe weakly referenced (list, dict, bytearray) falls back to a strong\nreference, as the tracking_add_observer docstring already promises; so\ndoes a method whose name does not resolve back to it. A weakly\nreferenceable owner (set, deque) is not kept alive by the registration.\n\nReplace test_unweakrefable_callable_falls_back_to_strong: it registered\nprint, which is weakly referenceable, and asserted nothing, so it never\nreached the fallback. The new test does, with a list owner. Update the\ntracking_add_observer docstring and docs/usage/debugging.md.\n\nAddresses #172\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T17:53:51Z",
          "tree_id": "1ddea9e172e20e2e59db9e291ea7403c621ff4f9",
          "url": "https://github.com/endavis/pydatatracker/commit/7baa785e2cee9a74c815a92ee28e0bd3e2555ff5"
        },
        "date": 1797443695500,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 752.3020658919386,
            "unit": "iter/sec",
            "range": "stddev: 0.00007424815703128901",
            "extra": "mean: 1.3292532951034604 msec\nrounds: 776"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 187.29891323494817,
            "unit": "iter/sec",
            "range": "stddev: 0.00006564807699343775",
            "extra": "mean: 5.339059275510039 msec\nrounds: 196"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 746.9897599321627,
            "unit": "iter/sec",
            "range": "stddev: 0.000024080553238491338",
            "extra": "mean: 1.3387064370076698 msec\nrounds: 762"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 798.9175097182167,
            "unit": "iter/sec",
            "range": "stddev: 0.00009482123593115984",
            "extra": "mean: 1.2516936828092633 msec\nrounds: 826"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 792.5757630978155,
            "unit": "iter/sec",
            "range": "stddev: 0.00004649932133631951",
            "extra": "mean: 1.2617090334575185 msec\nrounds: 807"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 136307.2547247488,
            "unit": "iter/sec",
            "range": "stddev: 4.640974533164945e-7",
            "extra": "mean: 7.336366666758447 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 78185.0640572849,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024958928743602472",
            "extra": "mean: 12.790166664918463 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32630.9343432221,
            "unit": "iter/sec",
            "range": "stddev: 0.000006362559659288463",
            "extra": "mean: 30.645766666737014 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 109042.53387261718,
            "unit": "iter/sec",
            "range": "stddev: 0.000003328661995525921",
            "extra": "mean: 9.170733332079331 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 57212.71113758869,
            "unit": "iter/sec",
            "range": "stddev: 0.000004319229004996964",
            "extra": "mean: 17.4786333336859 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 36554.29470782976,
            "unit": "iter/sec",
            "range": "stddev: 0.000007665964974415819",
            "extra": "mean: 27.356566663172543 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 116668.41670645947,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028458434904328223",
            "extra": "mean: 8.571299999005078 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 61777.20668287208,
            "unit": "iter/sec",
            "range": "stddev: 0.000004362399690418563",
            "extra": "mean: 16.187199999725028 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 41855.773375360506,
            "unit": "iter/sec",
            "range": "stddev: 0.000004154677486352034",
            "extra": "mean: 23.891566667089137 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26122.193218040276,
            "unit": "iter/sec",
            "range": "stddev: 0.000005530443124308648",
            "extra": "mean: 38.28162481048447 usec\nrounds: 27706"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 123621.61895240496,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019208682421474946",
            "extra": "mean: 8.08919999975899 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 85200.48302075453,
            "unit": "iter/sec",
            "range": "stddev: 0.000002120735597124708",
            "extra": "mean: 11.737022661672041 usec\nrounds: 89711"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4f9b5903b36f41a1e57fea6edd8f51656ef857d0",
          "message": "refactor: remove unreachable setattr fall-through in TrackedAttr (merges PR #179, addresses #178)\n\n_tracking_setattr_locked ended its not-monitored case with an\nobject.__setattr__ fall-through that could never run: __setattr__ calls\nit only for names that are monitored or declared, the monitored list is\nonly ever appended to, and declared fields are fixed in\n__init_subclass__. A name that is not monitored is therefore always a\ndeclared field, so the inner declared-field check was always true too.\n\nRemove both and handle the declared field directly, with a comment\nrecording why only declared fields reach this case. No behavior change.\n\nA targeted mutmut run on _tracking_setattr_locked goes from 53 killed\nand 6 surviving (the equivalent mutants recorded in #176) to 52 killed\nand none surviving.\n\nAddresses #178\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T18:09:51Z",
          "tree_id": "539fd0a746e9db79ef8d60061bd62c8265e8a9db",
          "url": "https://github.com/endavis/pydatatracker/commit/4f9b5903b36f41a1e57fea6edd8f51656ef857d0"
        },
        "date": 1797444654486,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 786.4580686231768,
            "unit": "iter/sec",
            "range": "stddev: 0.000017770281198115765",
            "extra": "mean: 1.271523606783847 msec\nrounds: 796"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 194.06324808623407,
            "unit": "iter/sec",
            "range": "stddev: 0.00005455219274301128",
            "extra": "mean: 5.152959202020773 msec\nrounds: 198"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 787.667941093433,
            "unit": "iter/sec",
            "range": "stddev: 0.00002426936351590923",
            "extra": "mean: 1.2695705230960774 msec\nrounds: 801"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 837.7381656829984,
            "unit": "iter/sec",
            "range": "stddev: 0.00010347331500215045",
            "extra": "mean: 1.1936903927311362 msec\nrounds: 853"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 751.3528285815743,
            "unit": "iter/sec",
            "range": "stddev: 0.00022135864759482106",
            "extra": "mean: 1.3309326350548638 msec\nrounds: 833"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 134550.26575026312,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012013645740070453",
            "extra": "mean: 7.4321666659216135 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 76683.19615891854,
            "unit": "iter/sec",
            "range": "stddev: 0.000005384120686727868",
            "extra": "mean: 13.040666666105 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35491.19818433986,
            "unit": "iter/sec",
            "range": "stddev: 0.000007929903154380447",
            "extra": "mean: 28.175999998817737 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 109581.03517277671,
            "unit": "iter/sec",
            "range": "stddev: 0.000003517098032225397",
            "extra": "mean: 9.12566666689448 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 57464.659239875466,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033626264164258398",
            "extra": "mean: 17.40199999839357 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 36250.57849965054,
            "unit": "iter/sec",
            "range": "stddev: 0.000005852585327692024",
            "extra": "mean: 27.585766666031002 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 114269.60767638496,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032668820355750445",
            "extra": "mean: 8.751233336094325 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 57374.97991663669,
            "unit": "iter/sec",
            "range": "stddev: 0.000004537618059882847",
            "extra": "mean: 17.42920000064411 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 43290.35563684094,
            "unit": "iter/sec",
            "range": "stddev: 0.000006942391551106801",
            "extra": "mean: 23.099833329827867 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 27535.820241575857,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022796793227351646",
            "extra": "mean: 36.31633237095721 usec\nrounds: 28056"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 127684.81259136793,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017749773846563576",
            "extra": "mean: 7.831785000149694 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 85658.6567834874,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010906648168678897",
            "extra": "mean: 11.674243299514034 usec\nrounds: 89470"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "70a3a77e7ac799961588b67d25fed1c99beb348b",
          "message": "refactor: mark recorded equivalent mutants with pragma no mutate (merges PR #181, addresses #180)\n\nAdds `# pragma: no mutate` to the 19 source lines whose only mutants are\nthe 22 recorded equivalent survivors, each with a one-line reason taken\nfrom the equivalence arguments in PRs #173 and #176. No marked line holds\na mutant the tests kill.\n\nThe other 54 survivors share their line with 155 killed or timed-out\nmutants. A pragma\nwould stop those from being generated, so they stay unmarked and keep the\nmutation tracking issue open.\n\nAddresses #180\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T18:47:44Z",
          "tree_id": "82d150ee3c7a878b36131a3cd02c4524af6622dc",
          "url": "https://github.com/endavis/pydatatracker/commit/70a3a77e7ac799961588b67d25fed1c99beb348b"
        },
        "date": 1797446915223,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 1118.014206355923,
            "unit": "iter/sec",
            "range": "stddev: 0.000013401379330054795",
            "extra": "mean: 894.4430171951205 usec\nrounds: 1105"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 289.9314518181816,
            "unit": "iter/sec",
            "range": "stddev: 0.00006600858575404897",
            "extra": "mean: 3.449091134228198 msec\nrounds: 298"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 1095.4807605516628,
            "unit": "iter/sec",
            "range": "stddev: 0.000019604954264447193",
            "extra": "mean: 912.8412255240515 usec\nrounds: 1144"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 1186.781788271248,
            "unit": "iter/sec",
            "range": "stddev: 0.000012788814533252763",
            "extra": "mean: 842.6148849626958 usec\nrounds: 1217"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1160.0718321501938,
            "unit": "iter/sec",
            "range": "stddev: 0.0000314661766942596",
            "extra": "mean: 862.015585833594 usec\nrounds: 1200"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 223792.08231319542,
            "unit": "iter/sec",
            "range": "stddev: 3.8972144634305324e-7",
            "extra": "mean: 4.468433331794586 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 132483.08631406436,
            "unit": "iter/sec",
            "range": "stddev: 5.199777653158917e-7",
            "extra": "mean: 7.548133334012164 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 73165.37813080876,
            "unit": "iter/sec",
            "range": "stddev: 0.000005526348167566301",
            "extra": "mean: 13.667666668955766 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 168823.8603899454,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027156378237504525",
            "extra": "mean: 5.9233333350524235 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 116923.50862521301,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023321523518468012",
            "extra": "mean: 8.552600001128969 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 109251.40933305894,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016426111557087039",
            "extra": "mean: 9.153200000847997 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 175986.10892484797,
            "unit": "iter/sec",
            "range": "stddev: 0.000002484398448469657",
            "extra": "mean: 5.682266663598057 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 123234.66342543128,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015693985621082377",
            "extra": "mean: 8.114600001363215 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 109631.49205565755,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016464777214081214",
            "extra": "mean: 9.121466662994257 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 37449.512046818694,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015156729477731102",
            "extra": "mean: 26.702617613543758 usec\nrounds: 40344"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 176991.93355487473,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014512896279318058",
            "extra": "mean: 5.649975001205121 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 117676.49806860753,
            "unit": "iter/sec",
            "range": "stddev: 7.604015839508259e-7",
            "extra": "mean: 8.497873546653146 usec\nrounds: 122820"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7b0d4e14dd189b60a321b8b4358daceaee79fea6",
          "message": "chore: synchronize with pyproject-template 809549b (merges PR #183, addresses #182)\n\nSyncs the following template improvements:\n- endavis/pyproject-template#1399 (accept triaged equivalent mutants in\n  the weekly mutation tracking issue: tools/mutation_issue.py matches\n  survivors against .config/mutation-accepted.toml by module, function\n  and diff; the workflow gathers mutmut show diffs; docs and the\n  mutation-triage skill describe the list)\n\nPlaceholder package names in the adopted docs, tests and example are\nreplaced with pydatatracker. The sync point moves from a9a9373 to\n809549b.\n\nAddresses #182\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T19:53:12Z",
          "tree_id": "53617d2d987ed78f814ac49f81ce0e806a62bb86",
          "url": "https://github.com/endavis/pydatatracker/commit/7b0d4e14dd189b60a321b8b4358daceaee79fea6"
        },
        "date": 1797450851865,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 553.0818574422818,
            "unit": "iter/sec",
            "range": "stddev: 0.000042079504464128675",
            "extra": "mean: 1.8080506285714815 msec\nrounds: 560"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 154.26078773824636,
            "unit": "iter/sec",
            "range": "stddev: 0.00007895555741793166",
            "extra": "mean: 6.482528805031292 msec\nrounds: 159"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 544.4888659755254,
            "unit": "iter/sec",
            "range": "stddev: 0.0001304014797312494",
            "extra": "mean: 1.8365848458780967 msec\nrounds: 558"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 591.0628234949094,
            "unit": "iter/sec",
            "range": "stddev: 0.00012748948762880127",
            "extra": "mean: 1.6918675312500224 msec\nrounds: 608"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 548.0414575987238,
            "unit": "iter/sec",
            "range": "stddev: 0.0004092405388574415",
            "extra": "mean: 1.8246794765884304 msec\nrounds: 598"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 87947.39572984447,
            "unit": "iter/sec",
            "range": "stddev: 9.311805877994996e-7",
            "extra": "mean: 11.370433333487046 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 63984.71191586808,
            "unit": "iter/sec",
            "range": "stddev: 0.000003025001464194232",
            "extra": "mean: 15.628733334220138 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 40746.47542810333,
            "unit": "iter/sec",
            "range": "stddev: 0.000007387228373129109",
            "extra": "mean: 24.542000001067287 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 66778.40920279891,
            "unit": "iter/sec",
            "range": "stddev: 0.000003288156662501868",
            "extra": "mean: 14.97490000043437 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 42149.986512414405,
            "unit": "iter/sec",
            "range": "stddev: 0.0000038257603829875036",
            "extra": "mean: 23.724799999769175 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 32423.45902099557,
            "unit": "iter/sec",
            "range": "stddev: 0.000004287883794079382",
            "extra": "mean: 30.841866666738348 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 67442.70742025536,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028658403303552025",
            "extra": "mean: 14.82739999995412 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 49433.00345103607,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032444369317790184",
            "extra": "mean: 20.229399999749376 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 42306.1356584583,
            "unit": "iter/sec",
            "range": "stddev: 0.000003976447085904123",
            "extra": "mean: 23.637233333554757 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17469.151593935734,
            "unit": "iter/sec",
            "range": "stddev: 0.000005205280751854992",
            "extra": "mean: 57.243764508125366 usec\nrounds: 18145"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 73588.98637893042,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023314257116243476",
            "extra": "mean: 13.588989999817613 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 57656.77825989058,
            "unit": "iter/sec",
            "range": "stddev: 0.000004519115007895998",
            "extra": "mean: 17.344014531863955 usec\nrounds: 64066"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0b08142a6265e6f2a9c0788f79698f757a2a271f",
          "message": "chore: accept the triaged equivalent mutants in mutation-accepted.toml (merges PR #185, addresses #184)\n\nAdds 51 [[accepted]] entries covering the 53 equivalent survivors of\nmutation run 49889971897; two pairs of mutants share a function and\ndiff, so one entry matches each pair. Each reason restates the\nequivalence argument from the PR that triaged it (#173-#176), with the\n_ObserverRef.get argument re-checked against #177. The entries sit above\nthe commented-out example, which test_the_shipped_example_entry_is_valid\nreads to the end of the file.\n\n_new_id's getrandbits(129) mutant is not equivalent: a 33-char id breaks\nthe documented 32-char format. test_ids_are_32_lowercase_hex checked\nonly two ids, so it caught the mutant on some runs only; it now checks\n1,000.\n\ntest_the_shipped_accepted_file_accepts_nothing asserts the accepted file\nis empty, so it fails once a project uses the list. It is skipped here as\na stopgap until endavis/pyproject-template#1400 is fixed and synced.\n\nAddresses #184\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T20:44:48Z",
          "tree_id": "c11de9bd0a8752f1f428e8efdff7c84c17a40c52",
          "url": "https://github.com/endavis/pydatatracker/commit/0b08142a6265e6f2a9c0788f79698f757a2a271f"
        },
        "date": 1797453951196,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 561.5870899645888,
            "unit": "iter/sec",
            "range": "stddev: 0.00006494185943119994",
            "extra": "mean: 1.780667714535702 msec\nrounds: 571"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 151.70122055083226,
            "unit": "iter/sec",
            "range": "stddev: 0.0000810041357111135",
            "extra": "mean: 6.591904774193419 msec\nrounds: 155"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 558.9832356261429,
            "unit": "iter/sec",
            "range": "stddev: 0.00007614180219698666",
            "extra": "mean: 1.7889624165201552 msec\nrounds: 569"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 603.5881217994346,
            "unit": "iter/sec",
            "range": "stddev: 0.00006875363707096595",
            "extra": "mean: 1.6567589120520971 msec\nrounds: 614"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 593.9560814986804,
            "unit": "iter/sec",
            "range": "stddev: 0.000023546284457287692",
            "extra": "mean: 1.683626165552144 msec\nrounds: 598"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 90282.04109362188,
            "unit": "iter/sec",
            "range": "stddev: 9.475619017091077e-7",
            "extra": "mean: 11.07640000033901 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 61447.07870282277,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036593171977889247",
            "extra": "mean: 16.274166666837196 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 37397.67062351467,
            "unit": "iter/sec",
            "range": "stddev: 0.000004468961427703905",
            "extra": "mean: 26.739633333505708 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 64815.81506013164,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031406424694587715",
            "extra": "mean: 15.428333333034063 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 37985.886976765345,
            "unit": "iter/sec",
            "range": "stddev: 0.000006565499270344835",
            "extra": "mean: 26.325566666685063 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 31618.687065985258,
            "unit": "iter/sec",
            "range": "stddev: 0.00000573421974154159",
            "extra": "mean: 31.626866666319607 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 65149.975241911634,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033048482291798946",
            "extra": "mean: 15.349200000258636 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 38349.145963312825,
            "unit": "iter/sec",
            "range": "stddev: 0.000006267159068261874",
            "extra": "mean: 26.07620000082041 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 43698.272168794196,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030363005768990814",
            "extra": "mean: 22.884200000798195 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17413.438481084704,
            "unit": "iter/sec",
            "range": "stddev: 0.000004180831346398175",
            "extra": "mean: 57.42691204188346 usec\nrounds: 18145"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 68649.13939945641,
            "unit": "iter/sec",
            "range": "stddev: 0.0000044828564502243325",
            "extra": "mean: 14.566824999526773 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 61790.8375749322,
            "unit": "iter/sec",
            "range": "stddev: 0.000002369830332366714",
            "extra": "mean: 16.18362914707743 usec\nrounds: 63780"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "26614e98f3a40e5cf702ab42fab062e420cfc20e",
          "message": "chore: synchronize with pyproject-template e543f1d (merges PR #187, addresses #186)\n\nSyncs the following template improvements:\n- endavis/pyproject-template#1401 (let downstream projects add accepted\n  mutants without failing shipped tests: the empty-file assertion becomes\n  a load check, the example extraction stops at the first non-comment\n  line, and a new test puts a real entry before and after the example)\n\nThe adopted docs line keeps the pydatatracker placeholder. The sync point\nmoves from 809549b to e543f1d.\n\nAddresses #186\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T20:50:55Z",
          "tree_id": "5509a5e26f6093d4039b680b8ae1e5efa292957e",
          "url": "https://github.com/endavis/pydatatracker/commit/26614e98f3a40e5cf702ab42fab062e420cfc20e"
        },
        "date": 1797454305685,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 753.586670932881,
            "unit": "iter/sec",
            "range": "stddev: 0.00006832537477614",
            "extra": "mean: 1.3269873772609044 msec\nrounds: 774"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 192.16534532165878,
            "unit": "iter/sec",
            "range": "stddev: 0.00007335237877407245",
            "extra": "mean: 5.20385191370554 msec\nrounds: 197"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 759.0878360488981,
            "unit": "iter/sec",
            "range": "stddev: 0.00003762766193199096",
            "extra": "mean: 1.317370602597277 msec\nrounds: 770"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 825.65985130148,
            "unit": "iter/sec",
            "range": "stddev: 0.00003986002741872814",
            "extra": "mean: 1.211152508413373 msec\nrounds: 832"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 800.7732612890755,
            "unit": "iter/sec",
            "range": "stddev: 0.00004557331243273382",
            "extra": "mean: 1.2487929459460367 msec\nrounds: 814"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 119738.01323032712,
            "unit": "iter/sec",
            "range": "stddev: 0.000003099059275526716",
            "extra": "mean: 8.351566666438734 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 80989.80338859417,
            "unit": "iter/sec",
            "range": "stddev: 0.000003019296762861131",
            "extra": "mean: 12.347233332595426 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 47347.662840612815,
            "unit": "iter/sec",
            "range": "stddev: 0.0000042325090587175785",
            "extra": "mean: 21.12036666659378 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 105356.68506439804,
            "unit": "iter/sec",
            "range": "stddev: 0.000003151787852963799",
            "extra": "mean: 9.491566666023726 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 58072.908602147596,
            "unit": "iter/sec",
            "range": "stddev: 0.00000445851924480421",
            "extra": "mean: 17.21973333298858 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 46045.10885710065,
            "unit": "iter/sec",
            "range": "stddev: 0.0000052451130762396785",
            "extra": "mean: 21.717833333904462 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 112857.05150897561,
            "unit": "iter/sec",
            "range": "stddev: 0.000003279175934723644",
            "extra": "mean: 8.86076666570072 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 61566.245277931994,
            "unit": "iter/sec",
            "range": "stddev: 0.0000039301308239783234",
            "extra": "mean: 16.242666667191468 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 44932.847857814944,
            "unit": "iter/sec",
            "range": "stddev: 0.000005556784524104194",
            "extra": "mean: 22.25543333385834 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26862.39286580921,
            "unit": "iter/sec",
            "range": "stddev: 0.000002637882443164808",
            "extra": "mean: 37.2267655005825 usec\nrounds: 27757"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 122658.52541220114,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036017467152424495",
            "extra": "mean: 8.152714999951627 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 86277.88349677935,
            "unit": "iter/sec",
            "range": "stddev: 0.000001043917910989331",
            "extra": "mean: 11.590455855785205 usec\nrounds: 89638"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "82cb65d1888c525e188d86b3cbf629b3a9c7ecd0",
          "message": "docs: add the #172 observer fix to the Unreleased changelog (merges PR #189, addresses #188)\n\nAdds a Fixed entry under Unreleased for weakly registered builtin\nbound-method observers, the only user-facing change since v0.2.0. The\nsection is no longer empty, so doit release_create can cut v0.2.1.\n\nAddresses #188\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc13hCtLjnswuwXe5q\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T21:01:16Z",
          "tree_id": "9f4918d63a415a843178f10ae3eb98040efe03ea",
          "url": "https://github.com/endavis/pydatatracker/commit/82cb65d1888c525e188d86b3cbf629b3a9c7ecd0"
        },
        "date": 1797454936567,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 873.497047187384,
            "unit": "iter/sec",
            "range": "stddev: 0.000019799536323541745",
            "extra": "mean: 1.144823560903782 msec\nrounds: 1018"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 235.63829476869566,
            "unit": "iter/sec",
            "range": "stddev: 0.0005671707614463525",
            "extra": "mean: 4.243792380952373 msec\nrounds: 252"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 981.1918472458517,
            "unit": "iter/sec",
            "range": "stddev: 0.00003589177682164872",
            "extra": "mean: 1.0191686802198179 msec\nrounds: 910"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 1029.7464038252983,
            "unit": "iter/sec",
            "range": "stddev: 0.00007719635201759087",
            "extra": "mean: 971.1128839928001 usec\nrounds: 1112"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1044.4972465907615,
            "unit": "iter/sec",
            "range": "stddev: 0.00003616042101883175",
            "extra": "mean: 957.398406998199 usec\nrounds: 1086"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 171339.47489899938,
            "unit": "iter/sec",
            "range": "stddev: 4.4279725939060525e-7",
            "extra": "mean: 5.836366666756021 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 75391.84913432277,
            "unit": "iter/sec",
            "range": "stddev: 0.000002774260863990827",
            "extra": "mean: 13.264033333607964 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32965.6926040722,
            "unit": "iter/sec",
            "range": "stddev: 0.000005994435544833737",
            "extra": "mean: 30.334566666330904 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 118861.30866449077,
            "unit": "iter/sec",
            "range": "stddev: 0.000004031572227779001",
            "extra": "mean: 8.413166666561741 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 54478.69338483283,
            "unit": "iter/sec",
            "range": "stddev: 0.0000074493466939596365",
            "extra": "mean: 18.355799999388484 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 35222.76047817734,
            "unit": "iter/sec",
            "range": "stddev: 0.00000403649944640504",
            "extra": "mean: 28.390733333338858 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 135817.8953915756,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025530050100203454",
            "extra": "mean: 7.362799998607747 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 81300.152032194,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015559023176057635",
            "extra": "mean: 12.300099999862368 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 38847.77499438791,
            "unit": "iter/sec",
            "range": "stddev: 0.0000054604295378982295",
            "extra": "mean: 25.741499999535716 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 33959.009507103736,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028424422063917156",
            "extra": "mean: 29.447266410724207 usec\nrounds: 36729"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 146141.03632787388,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018694660774891523",
            "extra": "mean: 6.842705000096316 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 102938.94089885372,
            "unit": "iter/sec",
            "range": "stddev: 0.00000173904317314091",
            "extra": "mean: 9.714496683840814 usec\nrounds: 117606"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8d6a3639e98ee039f58e33a41f70c7efe9ce2944",
          "message": "release: v0.2.1 (merges PR #190)\n\nchore: update changelog for v0.2.1",
          "timestamp": "2026-12-16T21:05:12Z",
          "tree_id": "e23b41dde701f818945ba59c80a9692f9fe643ce",
          "url": "https://github.com/endavis/pydatatracker/commit/8d6a3639e98ee039f58e33a41f70c7efe9ce2944"
        },
        "date": 1797455170331,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 587.1781542222362,
            "unit": "iter/sec",
            "range": "stddev: 0.00003019818275152777",
            "extra": "mean: 1.7030606346800807 msec\nrounds: 594"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 147.68145667745486,
            "unit": "iter/sec",
            "range": "stddev: 0.00044566310409726147",
            "extra": "mean: 6.771330825806112 msec\nrounds: 155"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 584.4435358725933,
            "unit": "iter/sec",
            "range": "stddev: 0.00005919827269397176",
            "extra": "mean: 1.7110292759196442 msec\nrounds: 598"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 623.459025850099,
            "unit": "iter/sec",
            "range": "stddev: 0.00003822222981775453",
            "extra": "mean: 1.6039546442309975 msec\nrounds: 624"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 604.0563032328481,
            "unit": "iter/sec",
            "range": "stddev: 0.00011149139233852204",
            "extra": "mean: 1.6554748202247065 msec\nrounds: 623"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 108675.57081277588,
            "unit": "iter/sec",
            "range": "stddev: 5.59231932938824e-7",
            "extra": "mean: 9.201700000479226 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 65042.90663749333,
            "unit": "iter/sec",
            "range": "stddev: 0.000003345163185721944",
            "extra": "mean: 15.374466666647399 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 22173.53898611922,
            "unit": "iter/sec",
            "range": "stddev: 0.000010691092114010545",
            "extra": "mean: 45.09879999877361 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 81412.89362825052,
            "unit": "iter/sec",
            "range": "stddev: 0.000003966192753964971",
            "extra": "mean: 12.283066667132895 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 43363.56737588663,
            "unit": "iter/sec",
            "range": "stddev: 0.000003459372826553254",
            "extra": "mean: 23.060833333469567 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 24875.29187028755,
            "unit": "iter/sec",
            "range": "stddev: 0.000007515680040294836",
            "extra": "mean: 40.20053333301613 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 81251.26954638961,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037153553194881343",
            "extra": "mean: 12.307500000711494 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 42002.10010659013,
            "unit": "iter/sec",
            "range": "stddev: 0.000007489382081226575",
            "extra": "mean: 23.808333332434962 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 32950.30435122694,
            "unit": "iter/sec",
            "range": "stddev: 0.000006861638101975099",
            "extra": "mean: 30.34873333310391 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 18917.985275656818,
            "unit": "iter/sec",
            "range": "stddev: 0.000012300999651643143",
            "extra": "mean: 52.859751470827845 usec\nrounds: 20907"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 96624.05224046933,
            "unit": "iter/sec",
            "range": "stddev: 0.000001765533557319275",
            "extra": "mean: 10.349389999824155 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 64124.59129482293,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014501584016510885",
            "extra": "mean: 15.59464130386956 usec\nrounds: 67829"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6129ed1842fe9144c05786db784aae22146106f0",
          "message": "chore(deps): bump pymdown-extensions from 13.1.2 to 14.0 (merges PR #200)\n\nBumps [pymdown-extensions](https://github.com/facelessuser/pymdown-extensions) from 13.1.2 to 14.0.\n- [Release notes](https://github.com/facelessuser/pymdown-extensions/releases)\n- [Commits](https://github.com/facelessuser/pymdown-extensions/compare/13.1.2...14.0)\n\n---\nupdated-dependencies:\n- dependency-name: pymdown-extensions\n  dependency-version: '14.0'\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-12-24T11:14:24Z",
          "tree_id": "ee959edb2714a2af4e3c6540a1f71ee75e4d7997",
          "url": "https://github.com/endavis/pydatatracker/commit/6129ed1842fe9144c05786db784aae22146106f0"
        },
        "date": 1798110929211,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 748.1158504276423,
            "unit": "iter/sec",
            "range": "stddev: 0.000024457281058773158",
            "extra": "mean: 1.3366913686274313 msec\nrounds: 765"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 190.29720721800345,
            "unit": "iter/sec",
            "range": "stddev: 0.00016307948488525063",
            "extra": "mean: 5.254937865979322 msec\nrounds: 194"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 761.5679675840889,
            "unit": "iter/sec",
            "range": "stddev: 0.00002502473474234213",
            "extra": "mean: 1.3130804374195064 msec\nrounds: 775"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 823.4368404093093,
            "unit": "iter/sec",
            "range": "stddev: 0.000032682034996260315",
            "extra": "mean: 1.2144222251495642 msec\nrounds: 835"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 811.6227522920892,
            "unit": "iter/sec",
            "range": "stddev: 0.000011551061583728887",
            "extra": "mean: 1.23209951566281 msec\nrounds: 830"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 140009.6140277793,
            "unit": "iter/sec",
            "range": "stddev: 4.0962232174628376e-7",
            "extra": "mean: 7.142366664917669 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 81205.30324932982,
            "unit": "iter/sec",
            "range": "stddev: 0.000002262036217069863",
            "extra": "mean: 12.314466666415075 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32788.71281432075,
            "unit": "iter/sec",
            "range": "stddev: 0.000006347567937662998",
            "extra": "mean: 30.498299999237588 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 102437.67522410466,
            "unit": "iter/sec",
            "range": "stddev: 0.000003410470909338706",
            "extra": "mean: 9.762033332094688 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 55446.203319025364,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031790273269174207",
            "extra": "mean: 18.035500000716336 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 37644.460619973455,
            "unit": "iter/sec",
            "range": "stddev: 0.000010907299766935386",
            "extra": "mean: 26.564333331672668 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 101497.4253562995,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032927861141409347",
            "extra": "mean: 9.852466665923506 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 62176.29466768794,
            "unit": "iter/sec",
            "range": "stddev: 0.000003301253514284264",
            "extra": "mean: 16.083299999536393 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 39775.50703629152,
            "unit": "iter/sec",
            "range": "stddev: 0.000006083519220792883",
            "extra": "mean: 25.14110000125432 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26912.7224413271,
            "unit": "iter/sec",
            "range": "stddev: 0.000003242389580523183",
            "extra": "mean: 37.1571475973907 usec\nrounds: 27907"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 126029.97999854814,
            "unit": "iter/sec",
            "range": "stddev: 0.00000207278767137483",
            "extra": "mean: 7.934620000824566 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 87407.90646428212,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010731298116548759",
            "extra": "mean: 11.440612645363318 usec\nrounds: 92192"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3663148105ef4c8cdc56536ecc5aed69925d34fd",
          "message": "chore: synchronize with pyproject-template 30fef38 (merges PR #204, addresses #203)\n\nSyncs the template from e543f1d to 30fef38. Main improvements taken\n(PR numbers are in endavis/pyproject-template):\n\n- Command hook split into modules, started through a launcher on every\n  host, with wider coverage of destructive, release and credential-file\n  commands (PRs 1434 to 1440, 1496, 1499, 1500, 1504)\n- Release and CI workflow checks: release tag guard, pinned publish\n  action, breaking-change footer, issue link format, dependabot update\n  types (PRs 1410, 1444, 1445, 1456, 1479, 1480)\n- Versioned repository settings with a read-only check\n  (PRs 1493, 1495, 1497, 1507)\n- Three-way drift report for template syncs (PRs 1476, 1494, 1498, 1501)\n- Safer GitHub, release and install tasks (PRs 1463, 1474, 1478, 1484)\n- Skill and doc tests check commands and structure, not wording\n  (PRs 1490, 1491, 1492)\n\nLocal differences from the template:\n\n- .github/repo-settings.toml leaves out [pages]; there is no Pages site\n- tests/test_hook_persistence.py wraps two returns in bool() for mypy 2.5.0\n- package_name restored in one test and two docs where the sync tool\n  replaced it\n\nAddresses #203\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sewmqjBtRRioLqJ4wC\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T13:32:10Z",
          "tree_id": "42ca8418f878136358f0ad5c96e19f894223101d",
          "url": "https://github.com/endavis/pydatatracker/commit/3663148105ef4c8cdc56536ecc5aed69925d34fd"
        },
        "date": 1798119193649,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 759.6096566119746,
            "unit": "iter/sec",
            "range": "stddev: 0.00007850035581284189",
            "extra": "mean: 1.3164656232257748 msec\nrounds: 775"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 195.20603721987587,
            "unit": "iter/sec",
            "range": "stddev: 0.0001410757583439914",
            "extra": "mean: 5.122792380000121 msec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 762.4373846944171,
            "unit": "iter/sec",
            "range": "stddev: 0.000015889181803624492",
            "extra": "mean: 1.3115831149869406 msec\nrounds: 774"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 819.9262945537602,
            "unit": "iter/sec",
            "range": "stddev: 0.00003210832162715812",
            "extra": "mean: 1.219621820451854 msec\nrounds: 841"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 823.1833254505489,
            "unit": "iter/sec",
            "range": "stddev: 0.00003777066051616124",
            "extra": "mean: 1.214796229567302 msec\nrounds: 832"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 136384.71400375743,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013550431820159332",
            "extra": "mean: 7.332199999865452 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 87363.4581911543,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024162798648651165",
            "extra": "mean: 11.446433333854126 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 28000.58987887592,
            "unit": "iter/sec",
            "range": "stddev: 0.000008877516065826989",
            "extra": "mean: 35.71353333361079 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 109718.097640239,
            "unit": "iter/sec",
            "range": "stddev: 0.000003162542407751577",
            "extra": "mean: 9.114266666188087 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 53109.659053548974,
            "unit": "iter/sec",
            "range": "stddev: 0.00000574791650642383",
            "extra": "mean: 18.828966666717406 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28882.47911772504,
            "unit": "iter/sec",
            "range": "stddev: 0.00001686306644665793",
            "extra": "mean: 34.623066666957435 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 102733.74495584905,
            "unit": "iter/sec",
            "range": "stddev: 0.000005208792622595159",
            "extra": "mean: 9.733899999749458 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 57415.059201396194,
            "unit": "iter/sec",
            "range": "stddev: 0.000004890885727956879",
            "extra": "mean: 17.41703333427343 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 44197.918278282385,
            "unit": "iter/sec",
            "range": "stddev: 0.0000073285104182510204",
            "extra": "mean: 22.62549999988058 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 27114.916072873028,
            "unit": "iter/sec",
            "range": "stddev: 0.000002541131015251508",
            "extra": "mean: 36.88006989630496 usec\nrounds: 27970"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 127312.14774602033,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014102778784508116",
            "extra": "mean: 7.8547099998260705 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 87077.94683273624,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013366179958430923",
            "extra": "mean: 11.48396392396402 usec\nrounds: 90531"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "afbdcd9817f8facc5893a24c49fdbfa8ba3aa94a",
          "message": "fix: record a change when the stored value's repr() raises (merges PR #205, addresses #196)\n\n* fix: record a change when the stored value's repr() raises\n\nChangeLogEntry and the snapshot/init paths called repr() directly, so a\nvalue with a raising repr() left the container changed with no entry\nrecorded and no observer notified. Add a shared safe_repr helper that\nreturns a placeholder built from type names only, and use it in\nChangeLogEntry, the tracked-method snapshots and the init entries.\n\nAddresses #196\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: add changelog entry for the raising repr() fix\n\nAlso tidy the safe_repr import placement and module docstring.\n\nAddresses #196\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T13:50:18Z",
          "tree_id": "a567ed7fbc474650e3ff1a29a811e2c03e9de86c",
          "url": "https://github.com/endavis/pydatatracker/commit/afbdcd9817f8facc5893a24c49fdbfa8ba3aa94a"
        },
        "date": 1798120285507,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 558.4789978981488,
            "unit": "iter/sec",
            "range": "stddev: 0.000051714129958521646",
            "extra": "mean: 1.79057762917411 msec\nrounds: 569"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 149.54268264254145,
            "unit": "iter/sec",
            "range": "stddev: 0.0000654368668828736",
            "extra": "mean: 6.687054039215978 msec\nrounds: 153"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 557.4152740344213,
            "unit": "iter/sec",
            "range": "stddev: 0.000045567608246254124",
            "extra": "mean: 1.7939946151139168 msec\nrounds: 569"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 605.6176932591866,
            "unit": "iter/sec",
            "range": "stddev: 0.00005122705963697732",
            "extra": "mean: 1.6512067119743632 msec\nrounds: 618"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 590.2624061222909,
            "unit": "iter/sec",
            "range": "stddev: 0.000022677738031015082",
            "extra": "mean: 1.694161765390865 msec\nrounds: 601"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 90315.47194639838,
            "unit": "iter/sec",
            "range": "stddev: 8.385674220595208e-7",
            "extra": "mean: 11.072299999644505 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 63996.72336415558,
            "unit": "iter/sec",
            "range": "stddev: 0.000003517514389160209",
            "extra": "mean: 15.625800000880947 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 35269.63637363122,
            "unit": "iter/sec",
            "range": "stddev: 0.0000076141593550720545",
            "extra": "mean: 28.352999997120303 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 67885.12930380116,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028737925389428275",
            "extra": "mean: 14.730766667980788 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 44134.91159487501,
            "unit": "iter/sec",
            "range": "stddev: 0.000004108825818513165",
            "extra": "mean: 22.65780000148728 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 31441.729043629777,
            "unit": "iter/sec",
            "range": "stddev: 0.000005367204503788844",
            "extra": "mean: 31.804866666599686 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 65796.83254060808,
            "unit": "iter/sec",
            "range": "stddev: 0.0000058713197672377344",
            "extra": "mean: 15.198299999970763 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 50392.050148697264,
            "unit": "iter/sec",
            "range": "stddev: 0.000003686056406187843",
            "extra": "mean: 19.8444000005793 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 37843.76328554647,
            "unit": "iter/sec",
            "range": "stddev: 0.000005857231389432941",
            "extra": "mean: 26.424433332768633 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17907.252043900564,
            "unit": "iter/sec",
            "range": "stddev: 0.000004525855495882162",
            "extra": "mean: 55.843297315995095 usec\nrounds: 18815"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 72614.49581468974,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029402534673517778",
            "extra": "mean: 13.771354999860819 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 63170.67817424402,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016972705103601336",
            "extra": "mean: 15.830129245117405 usec\nrounds: 65929"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1e6a879c869ade80efdaaa6624ed07e8885b4a65",
          "message": "fix: record and lock-check deletion of monitored TrackedAttr attributes (merges PR #206, addresses #192)\n\n* fix: record and lock-check deletion of monitored TrackedAttr attributes\n\n`del obj.attr` on a monitored attribute now checks the object and attribute\nlocks, records one `remove` entry (location is the attribute name, value the\nremoved value), then releases the child. Assigning after a delete records an\n`update` and keeps the original value. `unlock()` clears the lock of an unset\nattribute so it stays assignable.\n\nAddresses #192\n\nBREAKING CHANGE: `del` on a locked object or attribute now raises\nRuntimeError, and every `del` of a monitored attribute adds a `remove` entry.\nThis reverses the behavior recorded in #31 and #54. Call `unlock()` before\ndeleting a locked attribute.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* fix: record assignment after del for every monitored attribute\n\nThe assignment after a `del` was keyed off `_tracking_original_values`, which\nattributes monitored via `tracking_add_attribute_to_monitor` never get, so\ntheir re-assignment was silently dropped. Track deleted names in\n`_tracking_deleted_attributes` and record the next assignment as an update.\n\nAddresses #192\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T13:57:52Z",
          "tree_id": "020c475495503ce0d50d60479c577cc98d39b5d3",
          "url": "https://github.com/endavis/pydatatracker/commit/1e6a879c869ade80efdaaa6624ed07e8885b4a65"
        },
        "date": 1798120746712,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 900.2819055754497,
            "unit": "iter/sec",
            "range": "stddev: 0.000016699405806025784",
            "extra": "mean: 1.1107631885157256 msec\nrounds: 923"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 225.5320711504842,
            "unit": "iter/sec",
            "range": "stddev: 0.0000448438638821512",
            "extra": "mean: 4.433959192139725 msec\nrounds: 229"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 904.4999828951247,
            "unit": "iter/sec",
            "range": "stddev: 0.00003601254142120423",
            "extra": "mean: 1.1055832160429664 msec\nrounds: 935"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 961.552130897836,
            "unit": "iter/sec",
            "range": "stddev: 0.000020246854332485072",
            "extra": "mean: 1.0399852154310798 msec\nrounds: 998"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 957.0507069289253,
            "unit": "iter/sec",
            "range": "stddev: 0.000024982077698394104",
            "extra": "mean: 1.0448767163120274 msec\nrounds: 987"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 154987.4976524911,
            "unit": "iter/sec",
            "range": "stddev: 7.851413554919448e-7",
            "extra": "mean: 6.452133334278187 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 73766.62207916607,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028168678238154635",
            "extra": "mean: 13.556266666607069 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 29315.311582136677,
            "unit": "iter/sec",
            "range": "stddev: 0.000009988513314669357",
            "extra": "mean: 34.11186666729312 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 121874.42874213136,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033607545139824148",
            "extra": "mean: 8.205166664746837 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 61393.50989128075,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025868659716782427",
            "extra": "mean: 16.288366665643633 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 38775.11981604981,
            "unit": "iter/sec",
            "range": "stddev: 0.000005708229224707837",
            "extra": "mean: 25.78973333271506 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 119398.70810824515,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036284411415329717",
            "extra": "mean: 8.37529999984099 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 29851.667067395367,
            "unit": "iter/sec",
            "range": "stddev: 0.00000134680686259874",
            "extra": "mean: 33.49896666549057 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 15113.296829778103,
            "unit": "iter/sec",
            "range": "stddev: 0.000006726960535297822",
            "extra": "mean: 66.1668999995868 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 30807.696123540947,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028811734650170167",
            "extra": "mean: 32.45942169742042 usec\nrounds: 33875"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 132110.86743212043,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021306728949950747",
            "extra": "mean: 7.569400000448923 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 97754.57961443336,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012847976831304678",
            "extra": "mean: 10.229699763880433 usec\nrounds: 107159"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e8e33e4b3fe83e6eb5d2924cbc762e7114c78058",
          "message": "fix: lock the whole tree when an observer raises during lock() (merges PR #207, addresses #193)\n\n* fix: lock the whole tree when an observer raises during lock()\n\nlock() and unlock() now run in two phases: every flag in the subtree is\nset first with no user code running, then entries are recorded and\nobservers notified. Observer exceptions are collected and raised at the\nend (the single exception, or an ExceptionGroup), so a failing observer\nno longer leaves a partly locked tree or a missing lock entry. TrackedAttr\nfollows the same shape. A child reachable through two parents is locked\nand recorded once.\n\nAddresses #193\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: add changelog entry for the lock() observer-failure fix\n\nAddresses #193\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:03:50Z",
          "tree_id": "ae269602636e42872398867e3a9c687c171526f0",
          "url": "https://github.com/endavis/pydatatracker/commit/e8e33e4b3fe83e6eb5d2924cbc762e7114c78058"
        },
        "date": 1798121092919,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 654.543036557249,
            "unit": "iter/sec",
            "range": "stddev: 0.0002045154731952325",
            "extra": "mean: 1.527783421636838 msec\nrounds: 721"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 161.83773982322512,
            "unit": "iter/sec",
            "range": "stddev: 0.00006273348524216653",
            "extra": "mean: 6.179028458333001 msec\nrounds: 168"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 687.9559977723728,
            "unit": "iter/sec",
            "range": "stddev: 0.00003197311150126033",
            "extra": "mean: 1.4535813383966958 msec\nrounds: 724"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 726.2137645190442,
            "unit": "iter/sec",
            "range": "stddev: 0.00007188755065785297",
            "extra": "mean: 1.3770050209145768 msec\nrounds: 765"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 727.6622082959279,
            "unit": "iter/sec",
            "range": "stddev: 0.00004482771124815848",
            "extra": "mean: 1.3742640315783954 msec\nrounds: 760"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 118731.47295719656,
            "unit": "iter/sec",
            "range": "stddev: 7.116538522930753e-7",
            "extra": "mean: 8.422366665665018 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 57224.824891496006,
            "unit": "iter/sec",
            "range": "stddev: 0.000005994502678488604",
            "extra": "mean: 17.474933333498182 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26239.373054959036,
            "unit": "iter/sec",
            "range": "stddev: 0.000007722218667392165",
            "extra": "mean: 38.11066666514762 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 80344.94766174557,
            "unit": "iter/sec",
            "range": "stddev: 0.000004637799109403312",
            "extra": "mean: 12.446333330255282 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 55539.819276054935,
            "unit": "iter/sec",
            "range": "stddev: 0.000004002558818547958",
            "extra": "mean: 18.005099999148417 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 33293.52907107241,
            "unit": "iter/sec",
            "range": "stddev: 0.000003814128477003423",
            "extra": "mean: 30.035866665419537 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 83172.53310891616,
            "unit": "iter/sec",
            "range": "stddev: 0.000004856788318432985",
            "extra": "mean: 12.023199999096807 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 58313.11813293318,
            "unit": "iter/sec",
            "range": "stddev: 0.000004517175986750994",
            "extra": "mean: 17.14879999591782 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 36727.48329971609,
            "unit": "iter/sec",
            "range": "stddev: 0.000005663319556800718",
            "extra": "mean: 27.227566665525654 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 23593.72840352606,
            "unit": "iter/sec",
            "range": "stddev: 0.000004568188294773307",
            "extra": "mean: 42.38414475647482 usec\nrounds: 25498"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 95765.39775538514,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028486784186835537",
            "extra": "mean: 10.442185000414383 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 73322.87708624096,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016070430222573432",
            "extra": "mean: 13.63830825710534 usec\nrounds: 79956"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3b04888c0aa430d949fb8047e93c69a16f56a97b",
          "message": "fix: build init_data without calling the instance's __repr__ or __str__ (merges PR #208, addresses #195)\n\nA subclass that sets attributes after super().__init__() and reads them in\n__repr__ or __str__ could not be constructed, copied or unpickled.\ninit_data now comes from the base formatter (dict.__repr__, list.__repr__),\nand TrackedAttr records its class name.\n\nAddresses #195\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:08:50Z",
          "tree_id": "2b2fed6b23d0a9af2cd08dd945731e18c13138aa",
          "url": "https://github.com/endavis/pydatatracker/commit/3b04888c0aa430d949fb8047e93c69a16f56a97b"
        },
        "date": 1798121392124,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 563.4420672769004,
            "unit": "iter/sec",
            "range": "stddev: 0.00005660141102933632",
            "extra": "mean: 1.7748053581319756 msec\nrounds: 578"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 148.72976888859816,
            "unit": "iter/sec",
            "range": "stddev: 0.0003138393961868059",
            "extra": "mean: 6.723603535947277 msec\nrounds: 153"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 559.0567073317205,
            "unit": "iter/sec",
            "range": "stddev: 0.0002585734199908283",
            "extra": "mean: 1.788727309565472 msec\nrounds: 575"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 614.749794708975,
            "unit": "iter/sec",
            "range": "stddev: 0.00005453975117491195",
            "extra": "mean: 1.6266780544000086 msec\nrounds: 625"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 604.5083043688314,
            "unit": "iter/sec",
            "range": "stddev: 0.00003415902332395681",
            "extra": "mean: 1.654236993558099 msec\nrounds: 621"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 90896.69592121728,
            "unit": "iter/sec",
            "range": "stddev: 6.604677415869329e-7",
            "extra": "mean: 11.001499998049741 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 66074.20134195917,
            "unit": "iter/sec",
            "range": "stddev: 0.000001724332292071936",
            "extra": "mean: 15.134499996823553 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 38462.27811752029,
            "unit": "iter/sec",
            "range": "stddev: 0.000005956120405542341",
            "extra": "mean: 25.99950000217177 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 64858.694522031416,
            "unit": "iter/sec",
            "range": "stddev: 0.000003293059027756732",
            "extra": "mean: 15.418133333848042 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 41863.074253471816,
            "unit": "iter/sec",
            "range": "stddev: 0.0000043538144317397495",
            "extra": "mean: 23.887400001854076 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 33895.27940662658,
            "unit": "iter/sec",
            "range": "stddev: 0.00000735619673983999",
            "extra": "mean: 29.502633331427813 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 65796.39961956546,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035131091245609475",
            "extra": "mean: 15.198400000334306 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 48397.791125034244,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034696229663924654",
            "extra": "mean: 20.66209999990557 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 38888.312763170135,
            "unit": "iter/sec",
            "range": "stddev: 0.000004594927154867934",
            "extra": "mean: 25.71466666836386 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17756.187081838263,
            "unit": "iter/sec",
            "range": "stddev: 0.000004596258659419727",
            "extra": "mean: 56.31839737838986 usec\nrounds: 19148"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 71682.37824477522,
            "unit": "iter/sec",
            "range": "stddev: 0.000003015591508945467",
            "extra": "mean: 13.950430000875258 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 56712.790154906,
            "unit": "iter/sec",
            "range": "stddev: 0.000005259443103973194",
            "extra": "mean: 17.632706789219647 usec\nrounds: 63497"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "997feb07c8ae7c761ca4071731efdf5adb4aeb39",
          "message": "fix: refuse unlock() on a child while a parent locks it (merges PR #209, addresses #194)\n\n* fix: refuse unlock() on a child while a parent locks it (addresses #194)\n\nlock() protects the whole tree, so child.unlock() on a TrackBase or a\nTrackedAttr (whole-object form) now raises RuntimeError while any parent\nlocks it. Internal flag walks and a parent's own unlock() are unchanged;\nTrackedAttr.unlock(\"name\") keeps its per-attribute behaviour. ADR-0003\npoint 3 and the usage docs describe the enforcement.\n\nBREAKING CHANGE: child.unlock() raises RuntimeError while a parent locks\nthe child. Unlock the parent instead.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* fix: check for a locking parent inside the tree-lock hold in unlock() (addresses #194)\n\nThe parent-lock check ran before the tree lock was taken, so a concurrent\nparent.lock() could land between the check and the flag changes and the\nchild was then unlocked under a locked parent. The public unlock() on\nTrackBase and TrackedAttr now takes the tree lock, checks, then clears the\nflags in one hold. The internal rollback path still skips the check.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:14:09Z",
          "tree_id": "39ef2740adcc6396a8d455d748eee40ab32f70fc",
          "url": "https://github.com/endavis/pydatatracker/commit/997feb07c8ae7c761ca4071731efdf5adb4aeb39"
        },
        "date": 1798121714515,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 547.3031560460554,
            "unit": "iter/sec",
            "range": "stddev: 0.00014541039755620652",
            "extra": "mean: 1.8271409345131755 msec\nrounds: 565"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 140.24802346247063,
            "unit": "iter/sec",
            "range": "stddev: 0.000752105366395891",
            "extra": "mean: 7.130225263157401 msec\nrounds: 152"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 553.3429825726,
            "unit": "iter/sec",
            "range": "stddev: 0.00005711465348033944",
            "extra": "mean: 1.807197401060015 msec\nrounds: 566"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 598.351304583867,
            "unit": "iter/sec",
            "range": "stddev: 0.00002165340627181893",
            "extra": "mean: 1.6712589950739158 msec\nrounds: 609"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 585.2976119388798,
            "unit": "iter/sec",
            "range": "stddev: 0.00002361296060124523",
            "extra": "mean: 1.7085325133778708 msec\nrounds: 598"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 89494.53487374744,
            "unit": "iter/sec",
            "range": "stddev: 5.66194173999257e-7",
            "extra": "mean: 11.173866665833051 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 63962.20260612431,
            "unit": "iter/sec",
            "range": "stddev: 0.000002333809195309904",
            "extra": "mean: 15.634233332425158 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 30764.340026681926,
            "unit": "iter/sec",
            "range": "stddev: 0.000009359673899547708",
            "extra": "mean: 32.50516666805462 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 59525.81733889503,
            "unit": "iter/sec",
            "range": "stddev: 0.000004272889636963492",
            "extra": "mean: 16.799433333384663 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 46444.66118535724,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036691205275497665",
            "extra": "mean: 21.531000000389138 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 31177.998309645667,
            "unit": "iter/sec",
            "range": "stddev: 0.000004976306234917031",
            "extra": "mean: 32.073900000521384 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 61650.76077269504,
            "unit": "iter/sec",
            "range": "stddev: 0.000004604738283265868",
            "extra": "mean: 16.220399999392992 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 45524.76395526263,
            "unit": "iter/sec",
            "range": "stddev: 0.000004522135534455235",
            "extra": "mean: 21.966066666105156 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 40233.89303235881,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037937995911880556",
            "extra": "mean: 24.854666666129788 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17563.902884728657,
            "unit": "iter/sec",
            "range": "stddev: 0.00000551290095911338",
            "extra": "mean: 56.93495384044017 usec\nrounds: 18826"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 71605.92395702782,
            "unit": "iter/sec",
            "range": "stddev: 0.00000366622692814308",
            "extra": "mean: 13.965325000206974 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 60550.95394868651,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017142554141306422",
            "extra": "mean: 16.51501644131723 usec\nrounds: 63012"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b25c9fc66e032e7ef6800d7120a30737aa013a0d",
          "message": "chore: remove the template skeleton's examples and pages (merges PR #231, addresses #211)\n\nReplace the examples that imported a nonexistent API with three scripts that\nuse this package, and run them in a test. Delete the FastAPI example, the\nexample and deployment pages, the development-workflow half of the usage\nguide, the skeleton text in the API reference and REFACTORING_TODO.md.\nFix stale README references and list the removed template files in\nsync-exclude.toml.\n\nAddresses #211\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:28:04Z",
          "tree_id": "ca49f548a58d847a07aedad2c28f7ebba0ef8597",
          "url": "https://github.com/endavis/pydatatracker/commit/b25c9fc66e032e7ef6800d7120a30737aa013a0d"
        },
        "date": 1798122554030,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 765.2062733679712,
            "unit": "iter/sec",
            "range": "stddev: 0.000026597180190655924",
            "extra": "mean: 1.3068371690140623 msec\nrounds: 781"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 190.1007861314466,
            "unit": "iter/sec",
            "range": "stddev: 0.00007891856089972947",
            "extra": "mean: 5.260367515306027 msec\nrounds: 196"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 759.6894391527857,
            "unit": "iter/sec",
            "range": "stddev: 0.00007980114341638751",
            "extra": "mean: 1.3163273680824252 msec\nrounds: 777"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 826.2729194712527,
            "unit": "iter/sec",
            "range": "stddev: 0.000023502576569599786",
            "extra": "mean: 1.2102538718561882 msec\nrounds: 835"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 799.7527538293284,
            "unit": "iter/sec",
            "range": "stddev: 0.000054764388560436694",
            "extra": "mean: 1.2503864415744237 msec\nrounds: 813"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 139541.37402898096,
            "unit": "iter/sec",
            "range": "stddev: 5.444050424357462e-7",
            "extra": "mean: 7.166333332738381 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 84448.04755819052,
            "unit": "iter/sec",
            "range": "stddev: 0.000002795710353569564",
            "extra": "mean: 11.84160000041364 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 39297.10576844646,
            "unit": "iter/sec",
            "range": "stddev: 0.000005709178562418646",
            "extra": "mean: 25.44716666648128 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 114566.34727885267,
            "unit": "iter/sec",
            "range": "stddev: 0.00000350594036416234",
            "extra": "mean: 8.728566666841669 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 61178.6682231497,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030930111396176888",
            "extra": "mean: 16.345566666349974 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 46602.66567291824,
            "unit": "iter/sec",
            "range": "stddev: 0.0000040002076840542785",
            "extra": "mean: 21.457999999796584 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 111276.37714407984,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029018556908378186",
            "extra": "mean: 8.98663333283404 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 67134.66991314162,
            "unit": "iter/sec",
            "range": "stddev: 0.000002231467256802517",
            "extra": "mean: 14.895433332640096 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 48549.18842130269,
            "unit": "iter/sec",
            "range": "stddev: 0.000005906749232796002",
            "extra": "mean: 20.59766666585953 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 27186.63950282726,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023405882747464526",
            "extra": "mean: 36.78277338749446 usec\nrounds: 28295"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 119483.8774426825,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023341300667621715",
            "extra": "mean: 8.369330000022046 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 82548.85814646374,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036609314220810816",
            "extra": "mean: 12.114037946178888 usec\nrounds: 88810"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1135431e5c1e8acf438ca9f856b4fcc967720d0d",
          "message": "chore: add oracle property tests and close the thread-safety test gaps (merges PR #232, addresses #210)\n\n* test: add oracle property tests and close thread-safety test gaps (addresses #210)\n\nAdd Hypothesis state machines that drive TrackedList against list and\nTrackedDict against dict, an override guard for every mutating builtin\nmethod, and a test that pins the id() order of lock acquisition. Record\nworker exceptions in the thread-safety test so its assertion can fail,\nmake the coroutine observer test use a coroutine, and replace two wrong\naccepted mutants with tests that kill them.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* chore: make the lock-order and stray-entry tests deterministic (addresses #210)\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:32:36Z",
          "tree_id": "66a5b271900e4aaec6088db394ad1381792b13eb",
          "url": "https://github.com/endavis/pydatatracker/commit/1135431e5c1e8acf438ca9f856b4fcc967720d0d"
        },
        "date": 1798122830278,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 754.5107793270506,
            "unit": "iter/sec",
            "range": "stddev: 0.00004425379399270217",
            "extra": "mean: 1.3253621119792374 msec\nrounds: 768"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 191.94573706094707,
            "unit": "iter/sec",
            "range": "stddev: 0.00006007424759850417",
            "extra": "mean: 5.209805725888446 msec\nrounds: 197"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 755.1562635306833,
            "unit": "iter/sec",
            "range": "stddev: 0.00001675631344389146",
            "extra": "mean: 1.3242292334629735 msec\nrounds: 771"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 805.7189469315371,
            "unit": "iter/sec",
            "range": "stddev: 0.000050295391614362234",
            "extra": "mean: 1.2411275716034158 msec\nrounds: 817"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 808.2098808768268,
            "unit": "iter/sec",
            "range": "stddev: 0.000019970428020883236",
            "extra": "mean: 1.2373023686806455 msec\nrounds: 811"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 139260.89600446628,
            "unit": "iter/sec",
            "range": "stddev: 2.9768818269034666e-7",
            "extra": "mean: 7.180766666673814 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 90083.05658012832,
            "unit": "iter/sec",
            "range": "stddev: 9.909159723238595e-7",
            "extra": "mean: 11.100866666424736 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 43220.254739611555,
            "unit": "iter/sec",
            "range": "stddev: 0.000004700905489122587",
            "extra": "mean: 23.137300000305082 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 94461.11509097306,
            "unit": "iter/sec",
            "range": "stddev: 0.000004283005578669462",
            "extra": "mean: 10.586366665658412 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 50717.22610737104,
            "unit": "iter/sec",
            "range": "stddev: 0.000004766908663843966",
            "extra": "mean: 19.71716666607411 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 36788.41998611558,
            "unit": "iter/sec",
            "range": "stddev: 0.000005150549891823674",
            "extra": "mean: 27.182466666886285 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 111645.77028964489,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026126966293430788",
            "extra": "mean: 8.956900000830121 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 47604.46402933219,
            "unit": "iter/sec",
            "range": "stddev: 0.000004421230852568263",
            "extra": "mean: 21.006433333307463 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 46301.58382544079,
            "unit": "iter/sec",
            "range": "stddev: 0.000004026083308027824",
            "extra": "mean: 21.597533332122037 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26754.141829812696,
            "unit": "iter/sec",
            "range": "stddev: 0.000002399174948103605",
            "extra": "mean: 37.377390250868714 usec\nrounds: 28064"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 125988.696295711,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012004505230831644",
            "extra": "mean: 7.937219999902823 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 82313.75478089684,
            "unit": "iter/sec",
            "range": "stddev: 0.000001077897238629007",
            "extra": "mean: 12.148637887577902 usec\nrounds: 86081"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8f5f4de8accbae239ca278332b220c93404d1c3d",
          "message": "fix: record the caller, not the library, as the stack-derived actor (merges PR #234, addresses #219)\n\nWith tracking_capture_stack=True and no explicit actor, the actor and the\nfirst stack lines were frames inside pydatatracker, and those frames used up\npart of the 25-frame stack limit. find_relevant_actor and get_stack now skip\nframes whose file lies under the package directory (resolved once at import,\ncompared by path), so a user's file that merely has the package name in its\npath is kept. If every frame is inside the package, the unfiltered frames are\nused. Document add_to_ignore_in_stack in the debugging guide.\n\nAddresses #219\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:38:45Z",
          "tree_id": "acfdd6b5eef5ef6e3a685c9fa860951f59f590a1",
          "url": "https://github.com/endavis/pydatatracker/commit/8f5f4de8accbae239ca278332b220c93404d1c3d"
        },
        "date": 1798123192337,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 603.9106213690251,
            "unit": "iter/sec",
            "range": "stddev: 0.000023581082377085598",
            "extra": "mean: 1.6558741717989107 msec\nrounds: 617"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 160.0287180820293,
            "unit": "iter/sec",
            "range": "stddev: 0.000045413575910523284",
            "extra": "mean: 6.248878401234264 msec\nrounds: 162"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 608.1918023754108,
            "unit": "iter/sec",
            "range": "stddev: 0.00004967748416906803",
            "extra": "mean: 1.6442181497585242 msec\nrounds: 621"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 653.2178709726644,
            "unit": "iter/sec",
            "range": "stddev: 0.000050325653132268785",
            "extra": "mean: 1.530882794910318 msec\nrounds: 668"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 647.550833626499,
            "unit": "iter/sec",
            "range": "stddev: 0.00002462471299560835",
            "extra": "mean: 1.5442803067670674 msec\nrounds: 665"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 106262.39727828177,
            "unit": "iter/sec",
            "range": "stddev: 5.277426451756095e-7",
            "extra": "mean: 9.410666666790728 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 57482.93714793391,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016456908989197558",
            "extra": "mean: 17.39646666673404 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 32460.611752571564,
            "unit": "iter/sec",
            "range": "stddev: 0.000005827643041698309",
            "extra": "mean: 30.80656666677821 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 68526.7882587931,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027405707071086856",
            "extra": "mean: 14.592833334366636 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 32267.120127013517,
            "unit": "iter/sec",
            "range": "stddev: 0.000005114773363393987",
            "extra": "mean: 30.991300000238194 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 29726.840065963257,
            "unit": "iter/sec",
            "range": "stddev: 0.0000059668197191783464",
            "extra": "mean: 33.639633334085296 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 81006.86128274175,
            "unit": "iter/sec",
            "range": "stddev: 0.000002930573821968151",
            "extra": "mean: 12.344633333090846 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 45128.39027271704,
            "unit": "iter/sec",
            "range": "stddev: 0.000006797108101621467",
            "extra": "mean: 22.158999998822537 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 34784.14121459917,
            "unit": "iter/sec",
            "range": "stddev: 0.0000045519646004304775",
            "extra": "mean: 28.748733333117116 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 19263.08961608095,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034181966714922003",
            "extra": "mean: 51.91275231181988 usec\nrounds: 20655"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 81310.66283488371,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019083426655021348",
            "extra": "mean: 12.298510000228191 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 66973.75487244464,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011949831901439674",
            "extra": "mean: 14.931221967538736 usec\nrounds: 70240"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "09d4b4d50dd9be6a19787eb6bdedff89032f572a",
          "message": "fix: keep per-call state local and ignore entries from unlinked children (merges PR #233, addresses #212)\n\n* fix: keep per-call tracking state local and ignore entries from unlinked children (addresses #212)\n\nThe per-call context lived in the instance attribute _tracking_context, so a\nnested call, or a call from another thread entering after an observer unlinked\nthe object, could reset it and produce an entry with no action, location or\nvalue. Each tracked call now creates its own context and track_changes passes\nit to the method body as the first argument after self; the public signatures\nare unchanged. _tracking_notify_observers drops an entry whose source is\nneither the object nor a current child, so a former parent records nothing for\na container it no longer holds. ADR-0001's rationale is amended.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* fix: keep the per-call context off the method signatures (addresses #212)\n\nPassing the context as a parameter put a required first argument on every\nTrackedList and TrackedDict mutator in the source, which griffe and the API\npages read. The context now lives on a per-thread stack: the tracked call\npushes its own dict and pops it in a finally, and the body fetches it once as\nits first statement. The written signatures are the public ones again.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:43:02Z",
          "tree_id": "411d5aa69c12a90e5690efa274454abf304e43db",
          "url": "https://github.com/endavis/pydatatracker/commit/09d4b4d50dd9be6a19787eb6bdedff89032f572a"
        },
        "date": 1798123448937,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 744.8053018707832,
            "unit": "iter/sec",
            "range": "stddev: 0.00004039086925767503",
            "extra": "mean: 1.3426327625330072 msec\nrounds: 758"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 193.30111554232974,
            "unit": "iter/sec",
            "range": "stddev: 0.00024506700493266286",
            "extra": "mean: 5.173275887179329 msec\nrounds: 195"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 743.3769663040234,
            "unit": "iter/sec",
            "range": "stddev: 0.00004458295124512092",
            "extra": "mean: 1.3452125171053846 msec\nrounds: 760"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 788.8383163866635,
            "unit": "iter/sec",
            "range": "stddev: 0.000021578896460918803",
            "extra": "mean: 1.2676869001249578 msec\nrounds: 801"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 779.0933004594343,
            "unit": "iter/sec",
            "range": "stddev: 0.000032779220395966165",
            "extra": "mean: 1.283543318124153 msec\nrounds: 789"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 135666.18881803085,
            "unit": "iter/sec",
            "range": "stddev: 4.297824215228443e-7",
            "extra": "mean: 7.371033333451274 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 76364.0528973648,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023215967321799216",
            "extra": "mean: 13.095166666232672 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26903.078967516052,
            "unit": "iter/sec",
            "range": "stddev: 0.0000090696547685886",
            "extra": "mean: 37.17046666693591 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 106810.21959191572,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029490029829930823",
            "extra": "mean: 9.36240000086741 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 48162.51960568578,
            "unit": "iter/sec",
            "range": "stddev: 0.000004689816866513664",
            "extra": "mean: 20.76303333353735 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 31514.260202472287,
            "unit": "iter/sec",
            "range": "stddev: 0.000005134377720059209",
            "extra": "mean: 31.731666666937983 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 104150.75474534566,
            "unit": "iter/sec",
            "range": "stddev: 0.000003421685598178439",
            "extra": "mean: 9.601466666708802 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 56995.42896716141,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036427501263296494",
            "extra": "mean: 17.545266666492882 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 40138.07497812983,
            "unit": "iter/sec",
            "range": "stddev: 0.000005505523802447914",
            "extra": "mean: 24.91399999987228 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 27387.872919015266,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024127449738553383",
            "extra": "mean: 36.51251059025124 usec\nrounds: 28328"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 123070.48554378908,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027532990804727795",
            "extra": "mean: 8.125425000002906 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 85904.74331367055,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010845328836737604",
            "extra": "mean: 11.640800745409642 usec\nrounds: 89880"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "748bb8bf6a24cb855d7c98af67d2e4c783e924e9",
          "message": "fix: reject locks on unmonitored attributes and keep every original value (merges PR #235, addresses #218)\n\nlock(name) and unlock(name) on a TrackedAttr raise ValueError for a name\nthat is neither monitored nor a declared field. A monitored name that is\nunset can be locked, which refuses its first assignment. Monitoring now\nstores the original value, so tracking_get_original_value works for\nattributes added with tracking_add_attribute_to_monitor and raises\nKeyError for a name never monitored or never given a value.\n\nBREAKING CHANGE: TrackedAttr.lock(name) and unlock(name) raise ValueError\nfor an unmonitored name, and tracking_get_original_value raises KeyError\ninstead of returning None. Lock only monitored names and catch KeyError.\n\nAddresses #218\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:47:03Z",
          "tree_id": "9fc5141b91748ba6ff95a399ecdcdd7458bd69ed",
          "url": "https://github.com/endavis/pydatatracker/commit/748bb8bf6a24cb855d7c98af67d2e4c783e924e9"
        },
        "date": 1798123689673,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 519.479428441304,
            "unit": "iter/sec",
            "range": "stddev: 0.00009272483890495202",
            "extra": "mean: 1.9250040429906843 msec\nrounds: 535"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 144.82137886296482,
            "unit": "iter/sec",
            "range": "stddev: 0.0001241381697090743",
            "extra": "mean: 6.905057857143011 msec\nrounds: 147"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 521.5707273202139,
            "unit": "iter/sec",
            "range": "stddev: 0.00007900600754901927",
            "extra": "mean: 1.9172855139664664 msec\nrounds: 537"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 566.1422302150577,
            "unit": "iter/sec",
            "range": "stddev: 0.00009130574629523101",
            "extra": "mean: 1.766340588336141 msec\nrounds: 583"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 561.091831905427,
            "unit": "iter/sec",
            "range": "stddev: 0.00007448574744850182",
            "extra": "mean: 1.7822394537522905 msec\nrounds: 573"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 80778.27172630893,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022411384678872394",
            "extra": "mean: 12.37956666599871 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 58607.829615204035,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032250389539480287",
            "extra": "mean: 17.06256666669977 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 30945.92406025977,
            "unit": "iter/sec",
            "range": "stddev: 0.000005960790126716519",
            "extra": "mean: 32.314433333861345 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 58469.38835314292,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037891290378030428",
            "extra": "mean: 17.10296666625292 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 44022.028624924045,
            "unit": "iter/sec",
            "range": "stddev: 0.000004167431271207688",
            "extra": "mean: 22.715899999070643 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 30762.604977613493,
            "unit": "iter/sec",
            "range": "stddev: 0.000007033251860838366",
            "extra": "mean: 32.50699999976329 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 60855.50671426642,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037702251606742993",
            "extra": "mean: 16.43236666642641 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 35486.70608912397,
            "unit": "iter/sec",
            "range": "stddev: 0.00001003364263462608",
            "extra": "mean: 28.179566666134786 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 29093.561013382634,
            "unit": "iter/sec",
            "range": "stddev: 0.000008300092683012681",
            "extra": "mean: 34.371866666305095 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17824.892149810745,
            "unit": "iter/sec",
            "range": "stddev: 0.000005371879737901505",
            "extra": "mean: 56.10132120830911 usec\nrounds: 18969"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 74153.6656766254,
            "unit": "iter/sec",
            "range": "stddev: 0.000001968973992317192",
            "extra": "mean: 13.485509999746625 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 60257.94984113983,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017954482471310589",
            "extra": "mean: 16.595320661196332 usec\nrounds: 62736"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c00d9532a32841190f566430f2ebc5b47f19215d",
          "message": "chore: gate package coverage, benchmark children and limit the sdist (merges PR #236, addresses #213)\n\n* chore: gate package coverage, benchmark children and limit the sdist\n\nAdd a package-only coverage check (95%) after the combined gate in\n`doit code_coverage` and the CI coverage job, benchmarks for children,\nslice assignment and depth, and an sdist include list.\n\nAddresses #213\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* chore: benchmark containers that really hold tracked children (addresses #213)\n\nThe builders left auto-convert off, so the nested values were plain. Also keep\nthe root of the depth benchmark alive, and cover append and pop and moving a\nsubtree.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:51:42Z",
          "tree_id": "9c3baf96feed93033435168d7b7676327c8fda2c",
          "url": "https://github.com/endavis/pydatatracker/commit/c00d9532a32841190f566430f2ebc5b47f19215d"
        },
        "date": 1798123996088,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 357.15874829393874,
            "unit": "iter/sec",
            "range": "stddev: 0.00008551304332275342",
            "extra": "mean: 2.7998754189187833 msec\nrounds: 370"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 29.107822583609813,
            "unit": "iter/sec",
            "range": "stddev: 0.004925477693233817",
            "extra": "mean: 34.3550259428572 msec\nrounds: 35"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 357.20632623695724,
            "unit": "iter/sec",
            "range": "stddev: 0.0002865981225279059",
            "extra": "mean: 2.7995024907163533 msec\nrounds: 377"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 35.05576642425389,
            "unit": "iter/sec",
            "range": "stddev: 0.0008153932700623762",
            "extra": "mean: 28.52597737837887 msec\nrounds: 37"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 10574.904693702485,
            "unit": "iter/sec",
            "range": "stddev: 0.000013694920517231363",
            "extra": "mean: 94.56349999972247 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 3702.2714731328697,
            "unit": "iter/sec",
            "range": "stddev: 0.00001441731760328053",
            "extra": "mean: 270.1044499996641 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 10960.741910657343,
            "unit": "iter/sec",
            "range": "stddev: 0.000007920873948846282",
            "extra": "mean: 91.23470000034217 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 4007.6032248216234,
            "unit": "iter/sec",
            "range": "stddev: 0.0000177684824294279",
            "extra": "mean: 249.5257000010298 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 14819.183729825363,
            "unit": "iter/sec",
            "range": "stddev: 0.0000061673931623321606",
            "extra": "mean: 67.48009999952842 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7270.413959222274,
            "unit": "iter/sec",
            "range": "stddev: 0.000016803131080509157",
            "extra": "mean: 137.54374999948027 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 12381.401648903799,
            "unit": "iter/sec",
            "range": "stddev: 0.000020111445382785924",
            "extra": "mean: 80.76630000033447 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7140.057220348518,
            "unit": "iter/sec",
            "range": "stddev: 0.000029095421545661542",
            "extra": "mean: 140.054900001374 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 160.70147091989986,
            "unit": "iter/sec",
            "range": "stddev: 0.0008517298445416228",
            "extra": "mean: 6.222718399997973 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 14.554906109823078,
            "unit": "iter/sec",
            "range": "stddev: 0.013587564525451712",
            "extra": "mean: 68.7053555999995 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 14732.87818563699,
            "unit": "iter/sec",
            "range": "stddev: 0.000018828605461930903",
            "extra": "mean: 67.875399999906 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 3588.451287220857,
            "unit": "iter/sec",
            "range": "stddev: 0.000022915104150048157",
            "extra": "mean: 278.67175000011457 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 1831.7720682046343,
            "unit": "iter/sec",
            "range": "stddev: 0.00007913920006698712",
            "extra": "mean: 545.9194500001985 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 219.60475799184374,
            "unit": "iter/sec",
            "range": "stddev: 0.00017573141558303558",
            "extra": "mean: 4.553635399999578 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 8928.49074492215,
            "unit": "iter/sec",
            "range": "stddev: 0.000011362614872798575",
            "extra": "mean: 112.0010121048425 usec\nrounds: 9583"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4065.222299417321,
            "unit": "iter/sec",
            "range": "stddev: 0.000011883371268628326",
            "extra": "mean: 245.98900781965418 usec\nrounds: 4348"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 22095.24819567478,
            "unit": "iter/sec",
            "range": "stddev: 0.000006065826402616025",
            "extra": "mean: 45.25860000050841 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 13601.620769066629,
            "unit": "iter/sec",
            "range": "stddev: 0.000007228036083069985",
            "extra": "mean: 73.52065000034713 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 531.1302484417414,
            "unit": "iter/sec",
            "range": "stddev: 0.00007392481836050725",
            "extra": "mean: 1.8827773468633238 msec\nrounds: 542"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 146.82450126973387,
            "unit": "iter/sec",
            "range": "stddev: 0.00006416571057549107",
            "extra": "mean: 6.810852353333606 msec\nrounds: 150"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 532.0668245859349,
            "unit": "iter/sec",
            "range": "stddev: 0.0000307738385920276",
            "extra": "mean: 1.8794631685187664 msec\nrounds: 540"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 570.8985976576829,
            "unit": "iter/sec",
            "range": "stddev: 0.00007407957479516666",
            "extra": "mean: 1.7516245513701736 msec\nrounds: 584"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 561.776592593612,
            "unit": "iter/sec",
            "range": "stddev: 0.00007364821798210003",
            "extra": "mean: 1.7800670465517203 msec\nrounds: 580"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 87526.58620827668,
            "unit": "iter/sec",
            "range": "stddev: 5.031401639912917e-7",
            "extra": "mean: 11.425099998992511 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 59418.5302579866,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023286165443889545",
            "extra": "mean: 16.82976666804355 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 27972.65393339761,
            "unit": "iter/sec",
            "range": "stddev: 0.000007951168707353277",
            "extra": "mean: 35.749200000149514 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 58533.15903358384,
            "unit": "iter/sec",
            "range": "stddev: 0.000004139557807159788",
            "extra": "mean: 17.08433333362791 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 43003.9707059009,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037744927077321396",
            "extra": "mean: 23.25366666345493 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 21623.694379249722,
            "unit": "iter/sec",
            "range": "stddev: 0.000007823142034667378",
            "extra": "mean: 46.2455666668878 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 55860.40855836772,
            "unit": "iter/sec",
            "range": "stddev: 0.000007955933818474603",
            "extra": "mean: 17.901766668160235 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 39564.94387896695,
            "unit": "iter/sec",
            "range": "stddev: 0.000006695525971703564",
            "extra": "mean: 25.274899998824672 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 28149.639732914216,
            "unit": "iter/sec",
            "range": "stddev: 0.000013342854819085837",
            "extra": "mean: 35.52443333158332 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17470.20908780101,
            "unit": "iter/sec",
            "range": "stddev: 0.000005431407742468846",
            "extra": "mean: 57.240299470615604 usec\nrounds: 18703"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 71300.51062110958,
            "unit": "iter/sec",
            "range": "stddev: 0.000003172398232190034",
            "extra": "mean: 14.025144999507688 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 60912.464383883584,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018002877376174955",
            "extra": "mean: 16.4170011854681 usec\nrounds: 64111"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f7321e99e589bd5eb464bf19c92de4e5c378a60b",
          "message": "fix: stop dead parents accumulating on a long-lived child (merges PR #237, addresses #216)\n\nfix: forward through the child's parent table so dead parents leave nothing (addresses #216)\n\nA parent no longer registers a hook in the child's observer list. The child\nforwards through its weakly held parent table, after all of its own observers,\nand a weakref callback removes a dead parent's entry (one dict.pop, no lock, no\nuser code). Re-registering an observer at another priority moves it instead of\nadding a second entry, found through a keyed lookup rather than a scan.\n\nOrder change: an observer of a child with priority above 50 used to run after\nits parents; it now runs before them.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T14:56:18Z",
          "tree_id": "220d58a183b795c0088f20b15fa31f9c278b7e8b",
          "url": "https://github.com/endavis/pydatatracker/commit/f7321e99e589bd5eb464bf19c92de4e5c378a60b"
        },
        "date": 1798124284390,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 757.6396434401838,
            "unit": "iter/sec",
            "range": "stddev: 0.000026103138602509865",
            "extra": "mean: 1.3198886946561301 msec\nrounds: 786"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 76.54994906847561,
            "unit": "iter/sec",
            "range": "stddev: 0.00011707033280522716",
            "extra": "mean: 13.063365974358495 msec\nrounds: 78"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 768.0848618822678,
            "unit": "iter/sec",
            "range": "stddev: 0.000023194374954602437",
            "extra": "mean: 1.3019394726116607 msec\nrounds: 785"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 76.26982578997655,
            "unit": "iter/sec",
            "range": "stddev: 0.00006531426632505228",
            "extra": "mean: 13.111345012819223 msec\nrounds: 78"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 18111.118959479245,
            "unit": "iter/sec",
            "range": "stddev: 0.000007721564703999376",
            "extra": "mean: 55.2146999993397 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 5357.54515143573,
            "unit": "iter/sec",
            "range": "stddev: 0.000012997971277828474",
            "extra": "mean: 186.65264999810915 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 18972.721970309784,
            "unit": "iter/sec",
            "range": "stddev: 0.000004595932205791991",
            "extra": "mean: 52.70724999633103 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 5564.059292844196,
            "unit": "iter/sec",
            "range": "stddev: 0.000011684494306279678",
            "extra": "mean: 179.72489999991126 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 23845.121168594957,
            "unit": "iter/sec",
            "range": "stddev: 0.00000412847916687283",
            "extra": "mean: 41.93730000068285 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 9867.061086122636,
            "unit": "iter/sec",
            "range": "stddev: 0.000009583775357539805",
            "extra": "mean: 101.34729999862202 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 21808.157995542155,
            "unit": "iter/sec",
            "range": "stddev: 0.00000929135054172642",
            "extra": "mean: 45.8544000004224 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 9522.208885954933,
            "unit": "iter/sec",
            "range": "stddev: 0.0000056879233227701985",
            "extra": "mean: 105.01764999872876 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 549.096533036436,
            "unit": "iter/sec",
            "range": "stddev: 0.00003998303561697602",
            "extra": "mean: 1.8211734000033175 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 32.70719101152282,
            "unit": "iter/sec",
            "range": "stddev: 0.00008575919980162626",
            "extra": "mean: 30.574316199997043 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 38004.75059022781,
            "unit": "iter/sec",
            "range": "stddev: 0.0000065212133554850845",
            "extra": "mean: 26.31250000248997 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 6722.67325756781,
            "unit": "iter/sec",
            "range": "stddev: 0.000019971188045294524",
            "extra": "mean: 148.75035000017078 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 2982.8717538249775,
            "unit": "iter/sec",
            "range": "stddev: 0.000011166828510595312",
            "extra": "mean: 335.24739999890585 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 332.85558017149464,
            "unit": "iter/sec",
            "range": "stddev: 0.000031031341090316746",
            "extra": "mean: 3.00430595000023 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 16242.65003794774,
            "unit": "iter/sec",
            "range": "stddev: 0.000003812232838547361",
            "extra": "mean: 61.56630830952447 usec\nrounds: 17823"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 7210.891211141878,
            "unit": "iter/sec",
            "range": "stddev: 0.000006368735620415811",
            "extra": "mean: 138.6791134020791 usec\nrounds: 7760"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 36273.01976536976,
            "unit": "iter/sec",
            "range": "stddev: 0.000009010463032201863",
            "extra": "mean: 27.568699999847013 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23208.02162048949,
            "unit": "iter/sec",
            "range": "stddev: 0.0000063249306266731245",
            "extra": "mean: 43.08855000019207 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 828.4895159844232,
            "unit": "iter/sec",
            "range": "stddev: 0.00007544835581596567",
            "extra": "mean: 1.207015877336463 msec\nrounds: 856"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 221.59621215000547,
            "unit": "iter/sec",
            "range": "stddev: 0.00004843625451004517",
            "extra": "mean: 4.512712515695298 msec\nrounds: 223"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 836.6700728859742,
            "unit": "iter/sec",
            "range": "stddev: 0.000013364996099589883",
            "extra": "mean: 1.1952142575754414 msec\nrounds: 858"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 887.4610799556523,
            "unit": "iter/sec",
            "range": "stddev: 0.000012781931425794821",
            "extra": "mean: 1.1268099780217646 msec\nrounds: 910"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 878.0526495029078,
            "unit": "iter/sec",
            "range": "stddev: 0.00001294169648191294",
            "extra": "mean: 1.1388838705357023 msec\nrounds: 896"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 133815.06757822493,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014565673849323885",
            "extra": "mean: 7.472999999909765 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 65572.62386716453,
            "unit": "iter/sec",
            "range": "stddev: 0.000003983373332319711",
            "extra": "mean: 15.25026666655549 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31739.482328569415,
            "unit": "iter/sec",
            "range": "stddev: 0.000005355296319280084",
            "extra": "mean: 31.50650000047032 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 109967.04655526325,
            "unit": "iter/sec",
            "range": "stddev: 0.000003007754544689672",
            "extra": "mean: 9.093633332213358 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 66535.96046415837,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017124762420800342",
            "extra": "mean: 15.029466667707919 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34180.82797224645,
            "unit": "iter/sec",
            "range": "stddev: 0.000004539143091534755",
            "extra": "mean: 29.25616666781631 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 109525.42635022281,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028628473179330084",
            "extra": "mean: 9.130299998124277 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 28629.205033635873,
            "unit": "iter/sec",
            "range": "stddev: 0.000002737334678775435",
            "extra": "mean: 34.9293666668397 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 15109.506145410178,
            "unit": "iter/sec",
            "range": "stddev: 0.00000489102738921474",
            "extra": "mean: 66.18350000167084 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 29521.632733364226,
            "unit": "iter/sec",
            "range": "stddev: 0.000002896591459003432",
            "extra": "mean: 33.87346523249163 usec\nrounds: 32027"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 124576.44009216715,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017136287576507013",
            "extra": "mean: 8.027200000739754 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 94062.84014449733,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011583836988596645",
            "extra": "mean: 10.63119079185597 usec\nrounds: 101823"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bab93e3502823d97f470422c0de71cf26e63a9af",
          "message": "fix: handle list indexes in TrackedList the way list does (merges PR #238, addresses #215)\n\nfix: handle list indexes in TrackedList the way list does (addresses #215)\n\nNormalise the index once with operator.index() at the start of\n__setitem__, __delitem__, insert and pop, before any value is converted or\nlinked. Objects with __index__ and bool now work and record a plain int\nlocation; a float or other bad index raises list's TypeError and leaves no\nentry and no linked child. del of an out-of-range index uses list's message.\n\nThe oracle property tests now draw __index__ objects, bool and float indexes.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:00:32Z",
          "tree_id": "57e7ca3651f43a6320d0e58e63c05003d056bf99",
          "url": "https://github.com/endavis/pydatatracker/commit/bab93e3502823d97f470422c0de71cf26e63a9af"
        },
        "date": 1798124520646,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 404.53887899388735,
            "unit": "iter/sec",
            "range": "stddev: 0.00012593419565016286",
            "extra": "mean: 2.4719502918657916 msec\nrounds: 418"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 39.528301206970326,
            "unit": "iter/sec",
            "range": "stddev: 0.0007071605572691525",
            "extra": "mean: 25.298329790698478 msec\nrounds: 43"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 368.2308915337209,
            "unit": "iter/sec",
            "range": "stddev: 0.0005032944883322858",
            "extra": "mean: 2.7156874205607613 msec\nrounds: 428"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 40.58984498535254,
            "unit": "iter/sec",
            "range": "stddev: 0.0006964787365399527",
            "extra": "mean: 24.63670409090907 msec\nrounds: 44"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 11341.263144658651,
            "unit": "iter/sec",
            "range": "stddev: 0.000009635562515314319",
            "extra": "mean: 88.17359999895302 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 3676.888293555885,
            "unit": "iter/sec",
            "range": "stddev: 0.000016121472278439203",
            "extra": "mean: 271.96910000029106 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 11320.175892947393,
            "unit": "iter/sec",
            "range": "stddev: 0.000013519989327505151",
            "extra": "mean: 88.33784999957572 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 3964.9443411046086,
            "unit": "iter/sec",
            "range": "stddev: 0.000012726060912653786",
            "extra": "mean: 252.21034999987066 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 15083.752536115946,
            "unit": "iter/sec",
            "range": "stddev: 0.00000946086837226085",
            "extra": "mean: 66.29649999929654 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 8720.882064861475,
            "unit": "iter/sec",
            "range": "stddev: 0.000006633318159888012",
            "extra": "mean: 114.66730000044834 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 13980.079784492438,
            "unit": "iter/sec",
            "range": "stddev: 0.000015798304765850804",
            "extra": "mean: 71.5303499990938 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7786.339723344529,
            "unit": "iter/sec",
            "range": "stddev: 0.000014043384832785707",
            "extra": "mean: 128.4300500017821 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 278.4161240799862,
            "unit": "iter/sec",
            "range": "stddev: 0.0006604491317170138",
            "extra": "mean: 3.5917460000007395 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 18.322604007308716,
            "unit": "iter/sec",
            "range": "stddev: 0.001266179724807807",
            "extra": "mean: 54.57739520000047 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 19429.152082350374,
            "unit": "iter/sec",
            "range": "stddev: 0.000010787771260396415",
            "extra": "mean: 51.469050000818584 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 3489.4946147510227,
            "unit": "iter/sec",
            "range": "stddev: 0.00001834242932236921",
            "extra": "mean: 286.5744499999323 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 1841.6542032708433,
            "unit": "iter/sec",
            "range": "stddev: 0.000016333546657820672",
            "extra": "mean: 542.9901000002957 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 212.59971125767632,
            "unit": "iter/sec",
            "range": "stddev: 0.00005457410364078686",
            "extra": "mean: 4.703675250000572 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 9757.781839254618,
            "unit": "iter/sec",
            "range": "stddev: 0.000009066113984974906",
            "extra": "mean: 102.48230760572 usec\nrounds: 10663"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4173.182177275614,
            "unit": "iter/sec",
            "range": "stddev: 0.000014840091106934333",
            "extra": "mean: 239.6252925274477 usec\nrounds: 4550"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 22756.209316020853,
            "unit": "iter/sec",
            "range": "stddev: 0.000005980560503970967",
            "extra": "mean: 43.94405000027746 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 14220.897466808945,
            "unit": "iter/sec",
            "range": "stddev: 0.000007419618456757338",
            "extra": "mean: 70.31904999905692 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 515.4001774266883,
            "unit": "iter/sec",
            "range": "stddev: 0.00008414031351636295",
            "extra": "mean: 1.9402399219046493 msec\nrounds: 525"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 146.04318041464697,
            "unit": "iter/sec",
            "range": "stddev: 0.0002774467247793363",
            "extra": "mean: 6.847289939597261 msec\nrounds: 149"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 511.4429738551186,
            "unit": "iter/sec",
            "range": "stddev: 0.000035299047581340434",
            "extra": "mean: 1.9552522003817374 msec\nrounds: 524"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 555.0752205838183,
            "unit": "iter/sec",
            "range": "stddev: 0.00004571639301533053",
            "extra": "mean: 1.8015576320416855 msec\nrounds: 568"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 544.0533934040168,
            "unit": "iter/sec",
            "range": "stddev: 0.00007900002831616652",
            "extra": "mean: 1.8380548896924074 msec\nrounds: 553"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 81925.80252418805,
            "unit": "iter/sec",
            "range": "stddev: 5.91440092833465e-7",
            "extra": "mean: 12.206166667757165 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 57306.4807988594,
            "unit": "iter/sec",
            "range": "stddev: 0.0000042015882663481874",
            "extra": "mean: 17.450033330608978 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 34087.38414663945,
            "unit": "iter/sec",
            "range": "stddev: 0.0000064564703150574135",
            "extra": "mean: 29.33636666568873 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 54394.139935617924,
            "unit": "iter/sec",
            "range": "stddev: 0.0000052412391490778",
            "extra": "mean: 18.384333334135288 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 44083.223250462506,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029900584773110707",
            "extra": "mean: 22.68436666525986 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 25930.1131595914,
            "unit": "iter/sec",
            "range": "stddev: 0.000008003589335966597",
            "extra": "mean: 38.56519999914099 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 57190.24334689667,
            "unit": "iter/sec",
            "range": "stddev: 0.000004170204873262638",
            "extra": "mean: 17.48549999926278 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 41960.154634854145,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032202359603475348",
            "extra": "mean: 23.832133334641032 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 32109.1883634485,
            "unit": "iter/sec",
            "range": "stddev: 0.000007432504319866217",
            "extra": "mean: 31.143733335170513 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17264.626862928577,
            "unit": "iter/sec",
            "range": "stddev: 0.000005545397416840147",
            "extra": "mean: 57.921900539145 usec\nrounds: 18178"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 69362.17319697021,
            "unit": "iter/sec",
            "range": "stddev: 0.000003694425153454347",
            "extra": "mean: 14.417080000654892 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 59072.77183129901,
            "unit": "iter/sec",
            "range": "stddev: 0.000002042513775880237",
            "extra": "mean: 16.928272857346467 usec\nrounds: 62190"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a2f246bd54db5834b40ed4a8d447b1e6a311dc56",
          "message": "fix: prevent a deadlock when update() links another tree from a pair list (merges PR #239, addresses #214)\n\nfix: make every value a call links visible before its first tree lock (addresses #214)\n\nupdate, |=, extend, += and slice assignment now read a generator, set, deque,\ndict view or mapping-like argument once, before the pre-merge scan, and the\nscan looks inside the pairs of a list or tuple given to update. Two threads\ncross-linking trees through these shapes no longer deadlock. A locked\ncontainer is checked under its tree lock first and consumes nothing, so +=\nno longer reads its iterable before raising. Only a value made by a\n_tracking_convert_item hook still merges inside the mutation.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:04:28Z",
          "tree_id": "ba9b6aabb99274665c2d516047601b258636ef96",
          "url": "https://github.com/endavis/pydatatracker/commit/a2f246bd54db5834b40ed4a8d447b1e6a311dc56"
        },
        "date": 1798124749684,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 739.170148457722,
            "unit": "iter/sec",
            "range": "stddev: 0.00006945601786365761",
            "extra": "mean: 1.3528684864865004 msec\nrounds: 777"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 74.63294958071809,
            "unit": "iter/sec",
            "range": "stddev: 0.00022998957057541037",
            "extra": "mean: 13.398907662338413 msec\nrounds: 77"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 746.9170609288612,
            "unit": "iter/sec",
            "range": "stddev: 0.00002848435058581209",
            "extra": "mean: 1.338836736111512 msec\nrounds: 792"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 75.78198092646903,
            "unit": "iter/sec",
            "range": "stddev: 0.0001721548006942606",
            "extra": "mean: 13.195749012820029 msec\nrounds: 78"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 16447.31431824032,
            "unit": "iter/sec",
            "range": "stddev: 0.000010053241108237747",
            "extra": "mean: 60.80019999927799 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 4898.156309443104,
            "unit": "iter/sec",
            "range": "stddev: 0.00002008592865550189",
            "extra": "mean: 204.15845000130162 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 18196.110399314188,
            "unit": "iter/sec",
            "range": "stddev: 0.000006175065509644691",
            "extra": "mean: 54.956800000383055 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 5186.752929378293,
            "unit": "iter/sec",
            "range": "stddev: 0.00001518440406956995",
            "extra": "mean: 192.79884999647834 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 19837.17645617607,
            "unit": "iter/sec",
            "range": "stddev: 0.000006316498148625293",
            "extra": "mean: 50.410399998668254 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 8428.18908991518,
            "unit": "iter/sec",
            "range": "stddev: 0.000009229796349064554",
            "extra": "mean: 118.64944999828708 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 18567.274806657904,
            "unit": "iter/sec",
            "range": "stddev: 0.000013716364067313496",
            "extra": "mean: 53.85820000043395 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 8337.665445357597,
            "unit": "iter/sec",
            "range": "stddev: 0.000009137720953613096",
            "extra": "mean: 119.9376499997129 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 538.4171977338509,
            "unit": "iter/sec",
            "range": "stddev: 0.00004508346639304962",
            "extra": "mean: 1.8572958000021345 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 31.284725654416707,
            "unit": "iter/sec",
            "range": "stddev: 0.000582859727087886",
            "extra": "mean: 31.96448040000064 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 34313.20406310076,
            "unit": "iter/sec",
            "range": "stddev: 0.00000851517725012273",
            "extra": "mean: 29.143300000811223 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 6284.42292668077,
            "unit": "iter/sec",
            "range": "stddev: 0.000024340478800187433",
            "extra": "mean: 159.12359999745718 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 2881.4964418113104,
            "unit": "iter/sec",
            "range": "stddev: 0.000013019561263589441",
            "extra": "mean: 347.0418999967251 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 316.09460313169535,
            "unit": "iter/sec",
            "range": "stddev: 0.00007460493951532167",
            "extra": "mean: 3.1636098500023024 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 15075.588987084033,
            "unit": "iter/sec",
            "range": "stddev: 0.000006132488220911115",
            "extra": "mean: 66.33240007118442 usec\nrounds: 16847"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 6982.713991409191,
            "unit": "iter/sec",
            "range": "stddev: 0.000008947573549817597",
            "extra": "mean: 143.2107918540408 usec\nrounds: 7562"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 32199.43039379158,
            "unit": "iter/sec",
            "range": "stddev: 0.000008240271433211984",
            "extra": "mean: 31.05644999834567 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 19853.106861999255,
            "unit": "iter/sec",
            "range": "stddev: 0.000006304903017968906",
            "extra": "mean: 50.36995000082811 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 805.325380282789,
            "unit": "iter/sec",
            "range": "stddev: 0.00002947546599622474",
            "extra": "mean: 1.2417341170209382 msec\nrounds: 846"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 204.60107158741957,
            "unit": "iter/sec",
            "range": "stddev: 0.000039036817587467824",
            "extra": "mean: 4.88755993427303 msec\nrounds: 213"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 774.1008702511457,
            "unit": "iter/sec",
            "range": "stddev: 0.00007091326861687659",
            "extra": "mean: 1.2918213096383222 msec\nrounds: 830"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 837.4841115712458,
            "unit": "iter/sec",
            "range": "stddev: 0.00003269395085318633",
            "extra": "mean: 1.194052503424632 msec\nrounds: 876"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 834.8050803413528,
            "unit": "iter/sec",
            "range": "stddev: 0.00002890039227540606",
            "extra": "mean: 1.1978844206255894 msec\nrounds: 863"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 129731.41277052507,
            "unit": "iter/sec",
            "range": "stddev: 0.00000190440849202576",
            "extra": "mean: 7.7082333310348385 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 60972.75940445149,
            "unit": "iter/sec",
            "range": "stddev: 0.000003694601023139499",
            "extra": "mean: 16.400766666417134 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26190.671580332637,
            "unit": "iter/sec",
            "range": "stddev: 0.000008338463327503772",
            "extra": "mean: 38.181533334598804 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 97130.4429424856,
            "unit": "iter/sec",
            "range": "stddev: 0.0000038801266765644874",
            "extra": "mean: 10.295433333832687 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 50268.180747246006,
            "unit": "iter/sec",
            "range": "stddev: 0.000004463546486003474",
            "extra": "mean: 19.89329999882254 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28210.150574685616,
            "unit": "iter/sec",
            "range": "stddev: 0.000006967700561213998",
            "extra": "mean: 35.448233335462945 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 99930.71471434935,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025790832371122662",
            "extra": "mean: 10.006933332344184 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 55270.503048592036,
            "unit": "iter/sec",
            "range": "stddev: 0.000002173051742477493",
            "extra": "mean: 18.09283333500389 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 31677.681703047827,
            "unit": "iter/sec",
            "range": "stddev: 0.000002445854444019722",
            "extra": "mean: 31.567966664169944 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 26997.429813023715,
            "unit": "iter/sec",
            "range": "stddev: 0.0000048899336161950475",
            "extra": "mean: 37.04056300639383 usec\nrounds: 29870"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 113247.0126887428,
            "unit": "iter/sec",
            "range": "stddev: 0.000002168600706316494",
            "extra": "mean: 8.830254999736553 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 89375.97447700377,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015511209325014399",
            "extra": "mean: 11.188689195856519 usec\nrounds: 94751"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "effd076cc83e4c10293458c0609306839897ad2f",
          "message": "fix: address the audit's minor items, part one (merges PR #240, addresses #228)\n\nfix: address the audit's minor items M9, M10, M13, M14, M16, M19, M20 (addresses #228)\n\n- M9: telemetry_observer() reuses one counter per process; the missing-package\n  message says to install prometheus_client. No extra is declared: it needs a\n  lock update that needs network access.\n- M10: build_observer_from_config and load_observers_from_json errors name the\n  observer type, the missing key or path, and the entry index. Exception types\n  stay catchable (ConfigKeyError subclasses KeyError).\n- M13: TrackedList.sort takes key and reverse as keyword-only; a failed\n  comparison leaves the list unchanged, now documented.\n- M14: pop(unhashable, default) on an empty dict, tl *= 1.5 and d.update(a, b)\n  match the builtins.\n- M16: copy() moves to Breaking changes in the 0.2.0 changelog.\n- M19: history reads retry a copy instead of iterating the live deque.\n- M20: module headers name this project.\n\nBREAKING CHANGE: TrackedList.sort(key, reverse) now takes key and reverse as\nkeyword-only arguments, as list.sort does. Write tl.sort(key=f, reverse=True).\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:08:21Z",
          "tree_id": "dbaf146089ae52d8e2044c1baaeefc56ab5d1899",
          "url": "https://github.com/endavis/pydatatracker/commit/effd076cc83e4c10293458c0609306839897ad2f"
        },
        "date": 1798124981367,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 947.5072727856295,
            "unit": "iter/sec",
            "range": "stddev: 0.000017879884284014265",
            "extra": "mean: 1.055400869969097 msec\nrounds: 969"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 95.33783250854393,
            "unit": "iter/sec",
            "range": "stddev: 0.00032213055104926834",
            "extra": "mean: 10.489015469387587 msec\nrounds: 98"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 934.232588353629,
            "unit": "iter/sec",
            "range": "stddev: 0.000029839483254585993",
            "extra": "mean: 1.0703972570281144 msec\nrounds: 996"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 91.68809412842295,
            "unit": "iter/sec",
            "range": "stddev: 0.0006339950797736943",
            "extra": "mean: 10.906541459999701 msec\nrounds: 100"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 20813.040619071027,
            "unit": "iter/sec",
            "range": "stddev: 0.000009949952873599815",
            "extra": "mean: 48.04679999921291 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 5693.715134867055,
            "unit": "iter/sec",
            "range": "stddev: 0.000023755124558353444",
            "extra": "mean: 175.63225000074567 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 23708.76157282008,
            "unit": "iter/sec",
            "range": "stddev: 0.000005316724857303513",
            "extra": "mean: 42.17850000003409 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 5655.131423861241,
            "unit": "iter/sec",
            "range": "stddev: 0.00003203328208579953",
            "extra": "mean: 176.83054999935166 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 24947.26771310878,
            "unit": "iter/sec",
            "range": "stddev: 0.000008020395491752367",
            "extra": "mean: 40.08454999961941 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 10859.956516643853,
            "unit": "iter/sec",
            "range": "stddev: 0.00001625101833363488",
            "extra": "mean: 92.08140000076526 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 22992.707862980606,
            "unit": "iter/sec",
            "range": "stddev: 0.000018039424828998014",
            "extra": "mean: 43.49204999947176 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 10639.559905168206,
            "unit": "iter/sec",
            "range": "stddev: 0.00001886148196541447",
            "extra": "mean: 93.98885000067025 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 656.1700456792479,
            "unit": "iter/sec",
            "range": "stddev: 0.000059046745674822165",
            "extra": "mean: 1.5239952000015933 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 36.98760214783392,
            "unit": "iter/sec",
            "range": "stddev: 0.0004852688391658045",
            "extra": "mean: 27.036086199996134 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 39893.64354779918,
            "unit": "iter/sec",
            "range": "stddev: 0.000007926191832115124",
            "extra": "mean: 25.066649999061497 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 7463.970481551832,
            "unit": "iter/sec",
            "range": "stddev: 0.00001741203892868572",
            "extra": "mean: 133.97694999888188 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 3491.3433886265266,
            "unit": "iter/sec",
            "range": "stddev: 0.000008761130089649476",
            "extra": "mean: 286.42270000069914 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 391.4430394988747,
            "unit": "iter/sec",
            "range": "stddev: 0.0000452616585814818",
            "extra": "mean: 2.5546500999997335 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 20663.80948311938,
            "unit": "iter/sec",
            "range": "stddev: 0.000002955006503502117",
            "extra": "mean: 48.39378725480977 usec\nrounds: 22581"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 8449.979438760103,
            "unit": "iter/sec",
            "range": "stddev: 0.0000060520617628967055",
            "extra": "mean: 118.34348322943775 usec\nrounds: 9302"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 44250.23507826038,
            "unit": "iter/sec",
            "range": "stddev: 0.000005761735062919059",
            "extra": "mean: 22.598750000568657 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 26197.933244981963,
            "unit": "iter/sec",
            "range": "stddev: 0.000006817658205295787",
            "extra": "mean: 38.17095000009374 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 921.4730346405744,
            "unit": "iter/sec",
            "range": "stddev: 0.00016636028837633228",
            "extra": "mean: 1.0852189509702317 msec\nrounds: 979"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 252.82149437708455,
            "unit": "iter/sec",
            "range": "stddev: 0.000392340193860117",
            "extra": "mean: 3.955359897163233 msec\nrounds: 282"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 948.5444213418693,
            "unit": "iter/sec",
            "range": "stddev: 0.00004705646820675399",
            "extra": "mean: 1.0542468834357155 msec\nrounds: 978"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 1009.9883562756959,
            "unit": "iter/sec",
            "range": "stddev: 0.00003819650137888053",
            "extra": "mean: 990.1104243295164 usec\nrounds: 1044"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1010.6541079915984,
            "unit": "iter/sec",
            "range": "stddev: 0.0001527734175850481",
            "extra": "mean: 989.4582054262161 usec\nrounds: 1032"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 191796.23567561596,
            "unit": "iter/sec",
            "range": "stddev: 3.8543130606307484e-7",
            "extra": "mean: 5.213866666764488 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 113017.76262345289,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014406126355706525",
            "extra": "mean: 8.848166666789817 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 39690.72983293292,
            "unit": "iter/sec",
            "range": "stddev: 0.000009772155136231246",
            "extra": "mean: 25.194800000131558 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 131798.61172309914,
            "unit": "iter/sec",
            "range": "stddev: 0.000003706215285664752",
            "extra": "mean: 7.587333333229178 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 94279.14168610206,
            "unit": "iter/sec",
            "range": "stddev: 0.000002101314175936369",
            "extra": "mean: 10.606799999616594 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 54152.21103472208,
            "unit": "iter/sec",
            "range": "stddev: 0.000010937873386136595",
            "extra": "mean: 18.46646666668524 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 134547.24850699928,
            "unit": "iter/sec",
            "range": "stddev: 0.0000038549664460166145",
            "extra": "mean: 7.432333333431037 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 42121.461447218826,
            "unit": "iter/sec",
            "range": "stddev: 0.000028496032660417867",
            "extra": "mean: 23.74086666610727 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 74946.03885040023,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027092465664774818",
            "extra": "mean: 13.342933333622872 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 35800.60424043238,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022283446866618796",
            "extra": "mean: 27.932489443030768 usec\nrounds: 36895"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 172224.79124925053,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014216525534709804",
            "extra": "mean: 5.806364999756397 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 106942.4511541736,
            "unit": "iter/sec",
            "range": "stddev: 9.653648420673553e-7",
            "extra": "mean: 9.35082363652157 usec\nrounds: 114247"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d4ea5734968e7645917b767d7ac63bf6c432d3ec",
          "message": "refactor: count child occurrences and compute list positions on demand (merges PR #241, addresses #217)\n\nrefactor: count child occurrences and find list positions on demand (addresses #217)\n\nEach container counts how many times it holds a child; a store adds one,\na removal subtracts one, and zero unlinks, so no operation rescans unrelated\nitems or children. A list finds a child's first index only when a forwarded\nchange needs its label, checking a cached position first. A failed call is\nundone from the links it made, and slice assignment no longer compares every\nold item with every new one.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:12:44Z",
          "tree_id": "b0a074d1863c75c7ff96a6dab4c2650ee56137b3",
          "url": "https://github.com/endavis/pydatatracker/commit/d4ea5734968e7645917b767d7ac63bf6c432d3ec"
        },
        "date": 1798125244062,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 823.3304688889143,
            "unit": "iter/sec",
            "range": "stddev: 0.00003626518824152318",
            "extra": "mean: 1.214579124406147 msec\nrounds: 844"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 80.52140832748023,
            "unit": "iter/sec",
            "range": "stddev: 0.00024408189267842613",
            "extra": "mean: 12.419057500000548 msec\nrounds: 84"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 817.0463178316306,
            "unit": "iter/sec",
            "range": "stddev: 0.00002257558628194763",
            "extra": "mean: 1.2239208208586172 msec\nrounds: 815"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 79.50756971553062,
            "unit": "iter/sec",
            "range": "stddev: 0.0007884872210002614",
            "extra": "mean: 12.577418773808464 msec\nrounds: 84"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 23559.096226739373,
            "unit": "iter/sec",
            "range": "stddev: 0.000009014559516776166",
            "extra": "mean: 42.44644999857883 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 16581.369340592726,
            "unit": "iter/sec",
            "range": "stddev: 0.000006119843029758092",
            "extra": "mean: 60.30864999502228 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 25957.136978572842,
            "unit": "iter/sec",
            "range": "stddev: 0.000004329655987495298",
            "extra": "mean: 38.52505000168094 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 16060.438642969308,
            "unit": "iter/sec",
            "range": "stddev: 0.000013615073544445445",
            "extra": "mean: 62.264799998956725 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 24226.801622130708,
            "unit": "iter/sec",
            "range": "stddev: 0.00000617687645816309",
            "extra": "mean: 41.276600006767694 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 13633.999376641339,
            "unit": "iter/sec",
            "range": "stddev: 0.000038407874794185705",
            "extra": "mean: 73.3460500015326 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 23548.80490055107,
            "unit": "iter/sec",
            "range": "stddev: 0.00001569692023220164",
            "extra": "mean: 42.46499999567277 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 16006.825310573257,
            "unit": "iter/sec",
            "range": "stddev: 0.0000069359701525946505",
            "extra": "mean: 62.473349998981575 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 664.3978807828836,
            "unit": "iter/sec",
            "range": "stddev: 0.000053172952923389114",
            "extra": "mean: 1.5051222000010966 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 65.5629579777122,
            "unit": "iter/sec",
            "range": "stddev: 0.00040291818305207946",
            "extra": "mean: 15.25251500000877 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 71089.62625786383,
            "unit": "iter/sec",
            "range": "stddev: 0.000006929621784362132",
            "extra": "mean: 14.066749997709849 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 73808.09158128963,
            "unit": "iter/sec",
            "range": "stddev: 0.0000049143909387152675",
            "extra": "mean: 13.548649999961526 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 3414.4819104595776,
            "unit": "iter/sec",
            "range": "stddev: 0.00001019179201946691",
            "extra": "mean: 292.87019999628683 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 393.85904430723997,
            "unit": "iter/sec",
            "range": "stddev: 0.00003495502700277497",
            "extra": "mean: 2.538979400000585 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 18349.31182778535,
            "unit": "iter/sec",
            "range": "stddev: 0.000015719031627182928",
            "extra": "mean: 54.49795662013631 usec\nrounds: 20816"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 7896.021436359943,
            "unit": "iter/sec",
            "range": "stddev: 0.000005314291290470195",
            "extra": "mean: 126.64605941862777 usec\nrounds: 8398"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 39809.70958300731,
            "unit": "iter/sec",
            "range": "stddev: 0.000007052718264022471",
            "extra": "mean: 25.11950000325669 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 24799.649828835794,
            "unit": "iter/sec",
            "range": "stddev: 0.000003912563559431253",
            "extra": "mean: 40.32315000017661 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 882.8394801972596,
            "unit": "iter/sec",
            "range": "stddev: 0.0001538976716042905",
            "extra": "mean: 1.1327087453956663 msec\nrounds: 923"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 256.6485322849183,
            "unit": "iter/sec",
            "range": "stddev: 0.00016242600115756286",
            "extra": "mean: 3.896379188679132 msec\nrounds: 265"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 811.8862761392659,
            "unit": "iter/sec",
            "range": "stddev: 0.00025070712736526777",
            "extra": "mean: 1.2316995980708834 msec\nrounds: 933"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 981.2330980816297,
            "unit": "iter/sec",
            "range": "stddev: 0.00028751721480443725",
            "extra": "mean: 1.0191258345800407 msec\nrounds: 1070"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 1017.8617672419356,
            "unit": "iter/sec",
            "range": "stddev: 0.00012772101924098065",
            "extra": "mean: 982.4516768221536 usec\nrounds: 1083"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 180886.34298601843,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013397950745604844",
            "extra": "mean: 5.52833333623918 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 109624.68167949325,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013203637778414579",
            "extra": "mean: 9.122033329352538 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 53660.15948670059,
            "unit": "iter/sec",
            "range": "stddev: 0.000006670651745146303",
            "extra": "mean: 18.63579999697625 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 139199.50975780445,
            "unit": "iter/sec",
            "range": "stddev: 0.00000323287178798094",
            "extra": "mean: 7.183933346747533 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 90355.18623748682,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020841789661196455",
            "extra": "mean: 11.06743333328571 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 72943.89402265873,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034607369005736024",
            "extra": "mean: 13.70916666019184 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 156323.2765721717,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022389233482987374",
            "extra": "mean: 6.39699999851473 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 103852.22514616545,
            "unit": "iter/sec",
            "range": "stddev: 0.0000021859796452028234",
            "extra": "mean: 9.629066672308303 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 92414.03952235189,
            "unit": "iter/sec",
            "range": "stddev: 0.000003391860874723156",
            "extra": "mean: 10.82086666883697 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 35233.36100263461,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016571781189840416",
            "extra": "mean: 28.382191523687567 usec\nrounds: 36549"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 157760.80615235062,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018340376494139808",
            "extra": "mean: 6.338710002751213 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 100788.54286824883,
            "unit": "iter/sec",
            "range": "stddev: 0.000005360090879177711",
            "extra": "mean: 9.921762648232782 usec\nrounds: 111695"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "39674264f23c34b82290211662ab2a772c674f6b",
          "message": "fix: copy and pickle containers that take part in a cycle (merges PR #243, addresses #242)\n\nfix: copy and pickle containers that take part in a cycle (addresses #242)\n\nWhile a cycle is restored, one container is still an empty shell when the\nothers meet it. Counting held values read its id, and linking it read its\nlock, so deepcopy and pickle raised AttributeError. A value without an id is\nnow counted as held but not linked, and a parent that meets a shell child is\nlinked once that child has been restored.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:42:01Z",
          "tree_id": "41d9408883305c2f2cdd6cdc46735b2a59878f8d",
          "url": "https://github.com/endavis/pydatatracker/commit/39674264f23c34b82290211662ab2a772c674f6b"
        },
        "date": 1798127006097,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 609.7982713015022,
            "unit": "iter/sec",
            "range": "stddev: 0.00002976319950568002",
            "extra": "mean: 1.6398865773523497 msec\nrounds: 627"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 60.074177404456904,
            "unit": "iter/sec",
            "range": "stddev: 0.0002260734026547588",
            "extra": "mean: 16.646087274193953 msec\nrounds: 62"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 599.0708421059718,
            "unit": "iter/sec",
            "range": "stddev: 0.000023107963523313182",
            "extra": "mean: 1.6692516639344408 msec\nrounds: 610"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 58.93434452645549,
            "unit": "iter/sec",
            "range": "stddev: 0.00031025813595682365",
            "extra": "mean: 16.968034650001112 msec\nrounds: 60"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 20346.149034086335,
            "unit": "iter/sec",
            "range": "stddev: 0.000008199199018510255",
            "extra": "mean: 49.149349998600655 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 14361.367920209312,
            "unit": "iter/sec",
            "range": "stddev: 0.000006513431020551113",
            "extra": "mean: 69.63125000041259 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 22036.430625980214,
            "unit": "iter/sec",
            "range": "stddev: 0.000006266950415011003",
            "extra": "mean: 45.379400002332204 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 15524.11749298422,
            "unit": "iter/sec",
            "range": "stddev: 0.000006750858707422628",
            "extra": "mean: 64.41589999894859 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 21432.2991190498,
            "unit": "iter/sec",
            "range": "stddev: 0.000005992279096230977",
            "extra": "mean: 46.65854999714725 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 14258.91770532044,
            "unit": "iter/sec",
            "range": "stddev: 0.000013375134551338961",
            "extra": "mean: 70.13155000024085 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 19671.524878403037,
            "unit": "iter/sec",
            "range": "stddev: 0.000013560335699931651",
            "extra": "mean: 50.83489999790913 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 13961.410660848313,
            "unit": "iter/sec",
            "range": "stddev: 0.000006385057383681625",
            "extra": "mean: 71.6260000004354 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 506.47390134966696,
            "unit": "iter/sec",
            "range": "stddev: 0.00005476322563494064",
            "extra": "mean: 1.974435399998242 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 46.40982202621691,
            "unit": "iter/sec",
            "range": "stddev: 0.0017096720776621347",
            "extra": "mean: 21.547163000002456 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 55835.976235069495,
            "unit": "iter/sec",
            "range": "stddev: 0.0000061182870706108194",
            "extra": "mean: 17.909600000365344 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 62446.33517932239,
            "unit": "iter/sec",
            "range": "stddev: 0.00000502123339705396",
            "extra": "mean: 16.01375000035432 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 2538.137740424676,
            "unit": "iter/sec",
            "range": "stddev: 0.000017708428158982485",
            "extra": "mean: 393.98964999932673 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 289.0558372629515,
            "unit": "iter/sec",
            "range": "stddev: 0.000030489391109805674",
            "extra": "mean: 3.4595391999999947 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 16682.64148944524,
            "unit": "iter/sec",
            "range": "stddev: 0.000004023593180933076",
            "extra": "mean: 59.94254570732574 usec\nrounds: 17623"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 6728.287719715419,
            "unit": "iter/sec",
            "range": "stddev: 0.000011374052375964099",
            "extra": "mean: 148.6262243319012 usec\nrounds: 7110"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 36795.752301309694,
            "unit": "iter/sec",
            "range": "stddev: 0.000006851258982802857",
            "extra": "mean: 27.17704999781745 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 20731.661808286408,
            "unit": "iter/sec",
            "range": "stddev: 0.000009942396446058042",
            "extra": "mean: 48.23540000060689 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 666.1650830059585,
            "unit": "iter/sec",
            "range": "stddev: 0.00005555959796542874",
            "extra": "mean: 1.501129412979238 msec\nrounds: 678"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 186.02646139079917,
            "unit": "iter/sec",
            "range": "stddev: 0.00005144234830639096",
            "extra": "mean: 5.375579326315454 msec\nrounds: 190"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 671.6949719533629,
            "unit": "iter/sec",
            "range": "stddev: 0.00004855251938148306",
            "extra": "mean: 1.4887710073098952 msec\nrounds: 684"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 752.0652414759804,
            "unit": "iter/sec",
            "range": "stddev: 0.000049549383560716354",
            "extra": "mean: 1.329671875324846 msec\nrounds: 770"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 725.3146812493534,
            "unit": "iter/sec",
            "range": "stddev: 0.00004263732683606972",
            "extra": "mean: 1.3787119244263768 msec\nrounds: 741"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 126787.1708370797,
            "unit": "iter/sec",
            "range": "stddev: 4.99108770557436e-7",
            "extra": "mean: 7.887233332818747 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 83118.840548569,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016333864023629897",
            "extra": "mean: 12.030966666524517 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 34470.31760738985,
            "unit": "iter/sec",
            "range": "stddev: 0.000006902851747361655",
            "extra": "mean: 29.010466668448014 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 104999.00252101569,
            "unit": "iter/sec",
            "range": "stddev: 0.000003099245895730746",
            "extra": "mean: 9.523899998953311 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 51737.51833057488,
            "unit": "iter/sec",
            "range": "stddev: 0.000003420161011091816",
            "extra": "mean: 19.32833333076663 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 37049.93590494371,
            "unit": "iter/sec",
            "range": "stddev: 0.000005233126609756801",
            "extra": "mean: 26.990599999029047 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 100664.38491097902,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027745420630885815",
            "extra": "mean: 9.934000002923918 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 60503.26616763346,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022816513007956393",
            "extra": "mean: 16.52803333342945 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 43826.715016069254,
            "unit": "iter/sec",
            "range": "stddev: 0.000005085936486363451",
            "extra": "mean: 22.817133331424582 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 25968.71036939523,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026086217791110573",
            "extra": "mean: 38.50788066774871 usec\nrounds: 26598"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 121094.91600700632,
            "unit": "iter/sec",
            "range": "stddev: 0.000001767011328391426",
            "extra": "mean: 8.257985000312829 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 80098.82334055964,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011867153811108298",
            "extra": "mean: 12.484577903825835 usec\nrounds: 83417"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5e6365e0d50ca78ee731b2fe88fb2e3371c1c416",
          "message": "refactor: resolve the tree lock through a merge-only group (merges PR #244, addresses #225)\n\n* refactor: resolve the tree lock through a merge-only group (addresses #225)\n\nContainers point to a shared lock group. Linking two trees merges their\ngroups with one pointer instead of rewriting every node, and unlinking\nnever splits or replaces a lock. The group records its owning thread, so\nthe private RLock._is_owned is no longer used. A thread that holds both\ntrees' locks merges them instead of raising RuntimeError, so an observer\ncan store a node into another tree.\n\nValues made by a _tracking_convert_item hook are still not visible before\nthe lock is taken; that part waits for #220.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* refactor: assert the unfinished call stays exclusive after an observer unlinks (addresses #225)\n\nThe call-context test relied on a second thread entering the unfinished call\nafter an observer unlinked the item, and waited out a 5 s event timeout now\nthat unlinking keeps the lock. It now proves the second thread is blocked from\nthe lock state (it has asked for the lock while the first call owns it, and has\nchanged nothing), then checks both calls complete with their own action,\nlocation and value.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:45:47Z",
          "tree_id": "9b229f318f01b689bb6f162b55c6fd68e65fdeb6",
          "url": "https://github.com/endavis/pydatatracker/commit/5e6365e0d50ca78ee731b2fe88fb2e3371c1c416"
        },
        "date": 1798127242226,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 584.6953816302082,
            "unit": "iter/sec",
            "range": "stddev: 0.00008836137793330007",
            "extra": "mean: 1.7102922845257773 msec\nrounds: 601"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 56.70175829972617,
            "unit": "iter/sec",
            "range": "stddev: 0.00018332591082089776",
            "extra": "mean: 17.636137396551057 msec\nrounds: 58"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 575.8787714086233,
            "unit": "iter/sec",
            "range": "stddev: 0.000020193315448147673",
            "extra": "mean: 1.7364765809199019 msec\nrounds: 587"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 56.18855210254326,
            "unit": "iter/sec",
            "range": "stddev: 0.0002767062599752713",
            "extra": "mean: 17.79721958620708 msec\nrounds: 58"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 19910.958195269504,
            "unit": "iter/sec",
            "range": "stddev: 0.00000917714026853307",
            "extra": "mean: 50.223599999199564 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 14641.856529030478,
            "unit": "iter/sec",
            "range": "stddev: 0.000005562222389979681",
            "extra": "mean: 68.29734999911352 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 20368.548516573286,
            "unit": "iter/sec",
            "range": "stddev: 0.000010759022888377244",
            "extra": "mean: 49.09530000070106 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 14709.927583380222,
            "unit": "iter/sec",
            "range": "stddev: 0.000008646002885709768",
            "extra": "mean: 67.98129999836533 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 20238.162698690314,
            "unit": "iter/sec",
            "range": "stddev: 0.00000565224826728391",
            "extra": "mean: 49.411599999871214 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 13597.856977594707,
            "unit": "iter/sec",
            "range": "stddev: 0.0000075494657262934875",
            "extra": "mean: 73.54100000078745 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 18416.799804757073,
            "unit": "iter/sec",
            "range": "stddev: 0.00001633115952288488",
            "extra": "mean: 54.29825000007327 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 12247.14243564336,
            "unit": "iter/sec",
            "range": "stddev: 0.000012442034903977973",
            "extra": "mean: 81.6516999989858 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 529.4231130459832,
            "unit": "iter/sec",
            "range": "stddev: 0.0000620834155299644",
            "extra": "mean: 1.8888484000001426 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 52.2609738272247,
            "unit": "iter/sec",
            "range": "stddev: 0.0002758035489796463",
            "extra": "mean: 19.134737199999563 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 55709.685685419885,
            "unit": "iter/sec",
            "range": "stddev: 0.000006183158685441976",
            "extra": "mean: 17.95020000017189 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 44631.00203315532,
            "unit": "iter/sec",
            "range": "stddev: 0.000006571802849204008",
            "extra": "mean: 22.405949999892982 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5585.757435749717,
            "unit": "iter/sec",
            "range": "stddev: 0.000010438839286844888",
            "extra": "mean: 179.0267499981013 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 725.8491654945585,
            "unit": "iter/sec",
            "range": "stddev: 0.00007511147972347018",
            "extra": "mean: 1.3776967000005413 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 251161.62245331463,
            "unit": "iter/sec",
            "range": "stddev: 5.420132546937277e-7",
            "extra": "mean: 3.981500000804772 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 133135.40535900308,
            "unit": "iter/sec",
            "range": "stddev: 0.000001135217543139372",
            "extra": "mean: 7.511150000283351 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 258141.1258317102,
            "unit": "iter/sec",
            "range": "stddev: 6.175199351122662e-7",
            "extra": "mean: 3.8738499988255626 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 162728.633738136,
            "unit": "iter/sec",
            "range": "stddev: 6.648281611307547e-7",
            "extra": "mean: 6.145199999707529 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 16967.37829493423,
            "unit": "iter/sec",
            "range": "stddev: 0.000003790811892660535",
            "extra": "mean: 58.93662430444893 usec\nrounds: 17972"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 7786.852210637565,
            "unit": "iter/sec",
            "range": "stddev: 0.000007180428619858882",
            "extra": "mean: 128.4215974503673 usec\nrounds: 8158"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 33383.1855573482,
            "unit": "iter/sec",
            "range": "stddev: 0.000008722621023353582",
            "extra": "mean: 29.955199999776028 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 21709.02096674711,
            "unit": "iter/sec",
            "range": "stddev: 0.000004262279803848089",
            "extra": "mean: 46.063799999629396 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 644.1687078639917,
            "unit": "iter/sec",
            "range": "stddev: 0.00005130400646526199",
            "extra": "mean: 1.552388353845865 msec\nrounds: 650"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 184.50204763462767,
            "unit": "iter/sec",
            "range": "stddev: 0.00014486260215351287",
            "extra": "mean: 5.41999404787266 msec\nrounds: 188"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 636.8905648413767,
            "unit": "iter/sec",
            "range": "stddev: 0.00006940700899343521",
            "extra": "mean: 1.5701284572319878 msec\nrounds: 643"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 716.7459847760229,
            "unit": "iter/sec",
            "range": "stddev: 0.0000261724693514236",
            "extra": "mean: 1.3951944220691963 msec\nrounds: 725"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 700.1268452333923,
            "unit": "iter/sec",
            "range": "stddev: 0.000012985584920407337",
            "extra": "mean: 1.4283126076484653 msec\nrounds: 706"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 121594.34507334844,
            "unit": "iter/sec",
            "range": "stddev: 4.994726141802555e-7",
            "extra": "mean: 8.224066665244814 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 79787.8706405736,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017105492890149816",
            "extra": "mean: 12.533233334484825 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 36330.036584584646,
            "unit": "iter/sec",
            "range": "stddev: 0.000005605598768776153",
            "extra": "mean: 27.52543333315316 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 93680.6177767441,
            "unit": "iter/sec",
            "range": "stddev: 0.0000038502915575944045",
            "extra": "mean: 10.67456666845601 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 53669.663223831674,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035861150993337357",
            "extra": "mean: 18.6324999996638 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 40132.86654232448,
            "unit": "iter/sec",
            "range": "stddev: 0.000003902519015268147",
            "extra": "mean: 24.91723333406526 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 99020.03176525499,
            "unit": "iter/sec",
            "range": "stddev: 0.000003173269078823325",
            "extra": "mean: 10.098966665357997 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 55740.427975177256,
            "unit": "iter/sec",
            "range": "stddev: 0.000003341472173487579",
            "extra": "mean: 17.94029999994488 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 45065.480143207715,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031698838880984675",
            "extra": "mean: 22.189933333057372 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 24232.995927997872,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028507745296809884",
            "extra": "mean: 41.26604910805265 usec\nrounds: 24945"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 115264.67362349518,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024641634160692482",
            "extra": "mean: 8.675685000127942 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 71817.65751595306,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017103835083134247",
            "extra": "mean: 13.924152284942837 usec\nrounds: 75188"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6f083602923e3baf42c96e7d3989f5bbb1dc0744",
          "message": "refactor: route every mutation through one pipeline (merges PR #245, addresses #220)\n\n* refactor: route every mutation through one pipeline (addresses #220)\n\nEvery mutator of TrackedList, TrackedDict and TrackedAttr now runs through\n_run_tracked: the body fills its call-local context, then one place decides\nwhether anything changed, builds and records the entry, and only then notifies\nobservers, in the order the changes happened.\n\n- A call that changes nothing records nothing (extend([]), update({}), *= 1).\n- Assigning an equal value of the same type records nothing, in containers as\n  in TrackedAttr. The new object is still stored.\n- TrackedList.remove records the element it removed, not its argument.\n- An observer that raises while a child is linked no longer leaves it\n  registered but not stored.\n- check_lock loses its branch for an object without a tree lock.\n\nBREAKING CHANGE: assigning a value equal to the current one and of the same type no longer records a change in TrackedList and TrackedDict, as already in TrackedAttr.\nBREAKING CHANGE: a change made by an observer is delivered after the change being delivered, and its observer errors are raised by the outermost call.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* refactor: stop runaway observer chains and trim the per-write cost (addresses #220)\n\nAn observer that changes its own tree on every event never ended after the\npipeline change. A chain of changes, each made by an observer reacting to the\nprevious one, is now limited to MAX_OBSERVER_CHAIN links, and the changes made\nby observers reacting to other observers in one outermost call to\nMAX_OBSERVER_REACTIONS, so an observer making two changes per event also ends\nquickly. Past a limit the change is recorded at every parent, no further\nobserver runs, and the outermost call raises RecursionError.\n\nAlso shorten the no-nesting path: per-thread state with defaults, no\ngenerator for the same-value check, no observer sort or parent scan when there\nis nothing to notify.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T15:51:13Z",
          "tree_id": "4f16bad82478876fccbb6d6b02879920169f0c62",
          "url": "https://github.com/endavis/pydatatracker/commit/6f083602923e3baf42c96e7d3989f5bbb1dc0744"
        },
        "date": 1798127579654,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 517.8402138441265,
            "unit": "iter/sec",
            "range": "stddev: 0.0000263288229741329",
            "extra": "mean: 1.9310976113203269 msec\nrounds: 530"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 50.82829883757997,
            "unit": "iter/sec",
            "range": "stddev: 0.0000792313944471852",
            "extra": "mean: 19.674079653845283 msec\nrounds: 52"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 511.5944629077412,
            "unit": "iter/sec",
            "range": "stddev: 0.000031337933085104674",
            "extra": "mean: 1.9546732275332224 msec\nrounds: 523"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 50.58586520688582,
            "unit": "iter/sec",
            "range": "stddev: 0.0005098756928869991",
            "extra": "mean: 19.768368019607944 msec\nrounds: 51"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 15094.624426681763,
            "unit": "iter/sec",
            "range": "stddev: 0.000011491282552961125",
            "extra": "mean: 66.2487500008524 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 9120.330447720107,
            "unit": "iter/sec",
            "range": "stddev: 0.00000999518443598986",
            "extra": "mean: 109.64515000111419 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 16050.746038143165,
            "unit": "iter/sec",
            "range": "stddev: 0.00000846921733148751",
            "extra": "mean: 62.30240000206776 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 9531.702681150746,
            "unit": "iter/sec",
            "range": "stddev: 0.000009178879071119885",
            "extra": "mean: 104.91305000286388 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 15645.3511795255,
            "unit": "iter/sec",
            "range": "stddev: 0.000004635755533601837",
            "extra": "mean: 63.91674999974838 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 8976.757379790817,
            "unit": "iter/sec",
            "range": "stddev: 0.000012327977282403578",
            "extra": "mean: 111.39880000001767 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 15375.449251693522,
            "unit": "iter/sec",
            "range": "stddev: 0.000009821197991799985",
            "extra": "mean: 65.03874999879145 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 8831.862533890164,
            "unit": "iter/sec",
            "range": "stddev: 0.00001501601025858968",
            "extra": "mean: 113.22639999917783 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 426.5661290115591,
            "unit": "iter/sec",
            "range": "stddev: 0.000041872489743204535",
            "extra": "mean: 2.34430239999881 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 43.26246655778242,
            "unit": "iter/sec",
            "range": "stddev: 0.00008186096594606176",
            "extra": "mean: 23.114724600003456 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 49714.3908215262,
            "unit": "iter/sec",
            "range": "stddev: 0.000006531908190945811",
            "extra": "mean: 20.114900001289016 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 52902.07560811468,
            "unit": "iter/sec",
            "range": "stddev: 0.0000059022560926912346",
            "extra": "mean: 18.90285000172298 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5929.875662309761,
            "unit": "iter/sec",
            "range": "stddev: 0.000006753369407226056",
            "extra": "mean: 168.63760000163097 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 810.0203404211073,
            "unit": "iter/sec",
            "range": "stddev: 0.000024331414808214214",
            "extra": "mean: 1.2345368999994832 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 219801.95834859286,
            "unit": "iter/sec",
            "range": "stddev: 6.450385921423338e-7",
            "extra": "mean: 4.5495500017977974 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 98516.82915976214,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014217329865127966",
            "extra": "mean: 10.150549997689495 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 238931.4984260515,
            "unit": "iter/sec",
            "range": "stddev: 5.874733704026494e-7",
            "extra": "mean: 4.185299998482606 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 99948.02701833227,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011859629699528134",
            "extra": "mean: 10.005200000762215 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 12738.74760341665,
            "unit": "iter/sec",
            "range": "stddev: 0.0000045812794194894746",
            "extra": "mean: 78.50065258627079 usec\nrounds: 13707"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 6453.093987412485,
            "unit": "iter/sec",
            "range": "stddev: 0.000009937696272754474",
            "extra": "mean: 154.964425119271 usec\nrounds: 6911"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 26337.934131211674,
            "unit": "iter/sec",
            "range": "stddev: 0.000012010063118314256",
            "extra": "mean: 37.968050000358744 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 17812.008500106847,
            "unit": "iter/sec",
            "range": "stddev: 0.000009720295413760284",
            "extra": "mean: 56.14189999931796 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 652.4272797871602,
            "unit": "iter/sec",
            "range": "stddev: 0.000029048402195282084",
            "extra": "mean: 1.5327378713015 msec\nrounds: 676"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 204.99300308870176,
            "unit": "iter/sec",
            "range": "stddev: 0.000035507498514637025",
            "extra": "mean: 4.878215280193216 msec\nrounds: 207"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 648.0757306525875,
            "unit": "iter/sec",
            "range": "stddev: 0.000019481290232071136",
            "extra": "mean: 1.5430295453172398 msec\nrounds: 662"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 715.7931254302307,
            "unit": "iter/sec",
            "range": "stddev: 0.000025805105403168247",
            "extra": "mean: 1.3970516961851869 msec\nrounds: 734"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 708.0147918528057,
            "unit": "iter/sec",
            "range": "stddev: 0.0000268661873704439",
            "extra": "mean: 1.4123998700409879 msec\nrounds: 731"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 99341.3667360393,
            "unit": "iter/sec",
            "range": "stddev: 6.263308674457555e-7",
            "extra": "mean: 10.066300000251733 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 53090.20379551241,
            "unit": "iter/sec",
            "range": "stddev: 0.000003860117942560545",
            "extra": "mean: 18.835866666696194 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26517.22735836043,
            "unit": "iter/sec",
            "range": "stddev: 0.000004892599493388166",
            "extra": "mean: 37.71133333382674 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 78193.62304196623,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030844621583321987",
            "extra": "mean: 12.788766667881646 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 47475.1902563589,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017833237743599053",
            "extra": "mean: 21.06363333354011 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28070.070380969057,
            "unit": "iter/sec",
            "range": "stddev: 0.00000466530711338871",
            "extra": "mean: 35.62513333340197 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 81189.04056079654,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035592127262252743",
            "extra": "mean: 12.316933333522684 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 25775.432403929775,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028091431566882572",
            "extra": "mean: 38.79663333397806 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 14171.980765570841,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011908235815100705",
            "extra": "mean: 70.56176666774643 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 19114.212947543056,
            "unit": "iter/sec",
            "range": "stddev: 0.000004863443399842875",
            "extra": "mean: 52.317090049399084 usec\nrounds: 21255"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 80953.66657667742,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022058833320713147",
            "extra": "mean: 12.352744999546417 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 59494.45859331948,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016988601694410346",
            "extra": "mean: 16.808288093444183 usec\nrounds: 64309"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4fac764d60d7979d545186131a7b80c16ca15150",
          "message": "feat: define a structured change-entry format with real paths (merges PR #246, addresses #222)\n\n* feat: define a structured change-entry format with real paths (addresses #222)\n\nChangeLogEntry gets typed action, method, value and old_value (read through\nto extra) and a path tuple of the real keys and indexes, prefixed by each\nparent. FilteredObserver takes paths= (prefix match). to_dict() always\nserialises to JSON and gains path; rendered values are bounded by\nMAX_RENDERED_LENGTH with a visible marker. A key whose repr or str raises no\nlonger breaks a write. ADR-0005 and docs/usage/change-entries.md define the\nwhole target format and mark what #223 and #224 still build.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* fix: export integer keys too large to print (addresses #222)\n\njson.dumps raises for an int with more digits than Python converts to text,\nso such a key now gets the same type and repr form as other keys JSON has no\ntype for. The changelog entry moves from the 0.2.0 section to Unreleased.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T16:02:00Z",
          "tree_id": "8565b8466da6f35c53662821592564838c1e9ef8",
          "url": "https://github.com/endavis/pydatatracker/commit/4fac764d60d7979d545186131a7b80c16ca15150"
        },
        "date": 1798128215620,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 364.540179910568,
            "unit": "iter/sec",
            "range": "stddev: 0.00007361751277531067",
            "extra": "mean: 2.7431818359373397 msec\nrounds: 384"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 36.365656136537865,
            "unit": "iter/sec",
            "range": "stddev: 0.0005233450404784407",
            "extra": "mean: 27.498472631579016 msec\nrounds: 38"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 363.53323285953735,
            "unit": "iter/sec",
            "range": "stddev: 0.000056993635468204893",
            "extra": "mean: 2.7507801477571707 msec\nrounds: 379"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 35.04290512184325,
            "unit": "iter/sec",
            "range": "stddev: 0.0007750373889776411",
            "extra": "mean: 28.536446864865415 msec\nrounds: 37"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 11174.620202583239,
            "unit": "iter/sec",
            "range": "stddev: 0.000010678109469490393",
            "extra": "mean: 89.48850000010111 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 6883.546568399682,
            "unit": "iter/sec",
            "range": "stddev: 0.000019377326059985243",
            "extra": "mean: 145.2739499999467 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 11170.06422805614,
            "unit": "iter/sec",
            "range": "stddev: 0.000008908328687288782",
            "extra": "mean: 89.52499999850261 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 7217.433855750109,
            "unit": "iter/sec",
            "range": "stddev: 0.000010087320130301276",
            "extra": "mean: 138.5534000014843 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 11220.234121469673,
            "unit": "iter/sec",
            "range": "stddev: 0.000006622562400812835",
            "extra": "mean: 89.12469999948769 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7396.006600233612,
            "unit": "iter/sec",
            "range": "stddev: 0.000012290159294302107",
            "extra": "mean: 135.2080999993177 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 10639.803291281121,
            "unit": "iter/sec",
            "range": "stddev: 0.000022313137865730562",
            "extra": "mean: 93.98670000031473 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7145.472896352684,
            "unit": "iter/sec",
            "range": "stddev: 0.000015416207829272254",
            "extra": "mean: 139.9487499995189 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 302.2861295404765,
            "unit": "iter/sec",
            "range": "stddev: 0.000025763947359592694",
            "extra": "mean: 3.3081240000001344 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 30.507923551460426,
            "unit": "iter/sec",
            "range": "stddev: 0.00054071785228314",
            "extra": "mean: 32.778369800003304 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 38164.58860463924,
            "unit": "iter/sec",
            "range": "stddev: 0.000010258668530654469",
            "extra": "mean: 26.202300000122136 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 37130.68888554216,
            "unit": "iter/sec",
            "range": "stddev: 0.000009005858338975221",
            "extra": "mean: 26.93190000009338 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 4306.8538626435875,
            "unit": "iter/sec",
            "range": "stddev: 0.00001014445106141045",
            "extra": "mean: 232.18804999949327 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 601.8930620210751,
            "unit": "iter/sec",
            "range": "stddev: 0.00003922742809476463",
            "extra": "mean: 1.6614246999992588 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 137757.1754328861,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031785967325338962",
            "extra": "mean: 7.259149999683245 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 76637.45502256227,
            "unit": "iter/sec",
            "range": "stddev: 0.000001611237852778823",
            "extra": "mean: 13.048450000141543 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 179512.26518847962,
            "unit": "iter/sec",
            "range": "stddev: 7.231702336791854e-7",
            "extra": "mean: 5.5706499995977765 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 83633.0183138745,
            "unit": "iter/sec",
            "range": "stddev: 0.000001358409556998748",
            "extra": "mean: 11.957000000251128 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 9265.960963520183,
            "unit": "iter/sec",
            "range": "stddev: 0.0000066974936994267944",
            "extra": "mean: 107.92188785782399 usec\nrounds: 10130"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4736.070105323,
            "unit": "iter/sec",
            "range": "stddev: 0.000011990079795012576",
            "extra": "mean: 211.14552313659217 usec\nrounds: 5165"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 18192.86621349322,
            "unit": "iter/sec",
            "range": "stddev: 0.000010807461017089399",
            "extra": "mean: 54.966599999417554 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 12594.997770857439,
            "unit": "iter/sec",
            "range": "stddev: 0.000007207100931790417",
            "extra": "mean: 79.39659999891546 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 477.6501271912372,
            "unit": "iter/sec",
            "range": "stddev: 0.000049921997205371215",
            "extra": "mean: 2.09358261010078 msec\nrounds: 495"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 143.49278267606155,
            "unit": "iter/sec",
            "range": "stddev: 0.00026157793911563295",
            "extra": "mean: 6.9689916200003195 msec\nrounds: 150"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 474.4402408168561,
            "unit": "iter/sec",
            "range": "stddev: 0.00006259859643649253",
            "extra": "mean: 2.1077470120963473 msec\nrounds: 496"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 512.8806554227426,
            "unit": "iter/sec",
            "range": "stddev: 0.000049512518251316674",
            "extra": "mean: 1.9497713345724623 msec\nrounds: 538"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 513.2559467196188,
            "unit": "iter/sec",
            "range": "stddev: 0.00006664260182759514",
            "extra": "mean: 1.9483456672861101 msec\nrounds: 538"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 70565.65428407514,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014704781861275467",
            "extra": "mean: 14.171200000134831 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 42330.19242976911,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026870820017165982",
            "extra": "mean: 23.62380000183369 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 16235.892362806708,
            "unit": "iter/sec",
            "range": "stddev: 0.000053299798290667076",
            "extra": "mean: 61.59193333227601 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 52926.94846155401,
            "unit": "iter/sec",
            "range": "stddev: 0.000005092567933099304",
            "extra": "mean: 18.893966666648033 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 36600.58633943867,
            "unit": "iter/sec",
            "range": "stddev: 0.00000789822073235809",
            "extra": "mean: 27.321966668125697 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 24966.21239307621,
            "unit": "iter/sec",
            "range": "stddev: 0.000004979733642385579",
            "extra": "mean: 40.05413333250847 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 54718.76378852247,
            "unit": "iter/sec",
            "range": "stddev: 0.000003897791885987055",
            "extra": "mean: 18.275266668392003 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 36037.89745290348,
            "unit": "iter/sec",
            "range": "stddev: 0.000007341318639804479",
            "extra": "mean: 27.748566666711362 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 22174.637093987843,
            "unit": "iter/sec",
            "range": "stddev: 0.000006612454777867606",
            "extra": "mean: 45.096566665847604 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 13374.740264081429,
            "unit": "iter/sec",
            "range": "stddev: 0.000006477544945152555",
            "extra": "mean: 74.76780709420974 usec\nrounds: 14857"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 56878.93886956679,
            "unit": "iter/sec",
            "range": "stddev: 0.00000313836460332791",
            "extra": "mean: 17.581199999057162 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 44541.88712227222,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023569845810621747",
            "extra": "mean: 22.45077756258718 usec\nrounds: 48535"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5e16807e26a23f3c6b94ada399f8ad1dcade05f2",
          "message": "refactor: link values made by conversion hooks without waiting for a second lock (merges PR #247, addresses #225)\n\n* refactor: link a value made by a conversion hook without waiting for a second tree lock (addresses #225)\n\nA value returned by a _tracking_convert_item hook is known only once the hook has run\ninside the mutation, so two threads linking each other's trees through hooks could each\nwait for the lock the other held. The link now tries the other group without blocking\nwhile this thread holds a lock or is inside a tracked call. When the group is busy the\nlink is deferred: the value is stored and counted as held but unlinked, the call\nfinishes, and the outermost tracked call on the thread links it after its locks are\nreleased, taking both groups in id order. The hook still runs once per stored value and\nsees the state it saw before. A call that fails, or a value removed meanwhile, links\nnothing. Covers every mutator, tracking_add_attribute_to_monitor, construction with\ntracking_parent= and hooks that mutate their container or build a container around a\nnode of another tree.\n\nReplaces the test that pinned the old behavior, and amends ADR-0003, the threading page\nand the changelog.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* fix: settle deferred links only once the thread holds neither tree lock (addresses #225)\n\nA store made inside a wider hold of the container's lock settled its deferred link when the\ninner call ended, and so waited for the other tree with a lock held. It now waits for the\noutermost hold. A deferred link that raises no longer holds back the ones after it; the\nfirst error is raised at the end.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T16:13:44Z",
          "tree_id": "b565f5d16b443bb38e0191c1797f163df272f939",
          "url": "https://github.com/endavis/pydatatracker/commit/5e16807e26a23f3c6b94ada399f8ad1dcade05f2"
        },
        "date": 1798128917056,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 276.3559670322425,
            "unit": "iter/sec",
            "range": "stddev: 0.00007775520899189346",
            "extra": "mean: 3.6185214697511117 msec\nrounds: 281"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 26.64142003914402,
            "unit": "iter/sec",
            "range": "stddev: 0.0012977992945625272",
            "extra": "mean: 37.53553671428581 msec\nrounds: 28"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 277.4823361681957,
            "unit": "iter/sec",
            "range": "stddev: 0.00014940449264808266",
            "extra": "mean: 3.603832999999866 msec\nrounds: 286"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 25.562479956944678,
            "unit": "iter/sec",
            "range": "stddev: 0.0023080228033151838",
            "extra": "mean: 39.119835074074075 msec\nrounds: 27"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 10215.214131367406,
            "unit": "iter/sec",
            "range": "stddev: 0.000011639482339366195",
            "extra": "mean: 97.8931999995325 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 7949.893411721787,
            "unit": "iter/sec",
            "range": "stddev: 0.000007444141987692431",
            "extra": "mean: 125.7878500013021 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 10686.295253843364,
            "unit": "iter/sec",
            "range": "stddev: 0.000010232456801058218",
            "extra": "mean: 93.57779999952243 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 8244.386706274847,
            "unit": "iter/sec",
            "range": "stddev: 0.000008796435361003221",
            "extra": "mean: 121.29464999972583 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 10027.590916307776,
            "unit": "iter/sec",
            "range": "stddev: 0.000007682448131421897",
            "extra": "mean: 99.72485000098175 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7858.218871872481,
            "unit": "iter/sec",
            "range": "stddev: 0.000008254611502644978",
            "extra": "mean: 127.25529999926266 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 10073.668739562963,
            "unit": "iter/sec",
            "range": "stddev: 0.000016051221022939686",
            "extra": "mean: 99.26869999929977 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7478.6316796694655,
            "unit": "iter/sec",
            "range": "stddev: 0.0000082151366715319",
            "extra": "mean: 133.71429999935458 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 231.50384946915077,
            "unit": "iter/sec",
            "range": "stddev: 0.00005401501610015947",
            "extra": "mean: 4.31958260000016 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 22.664263601993333,
            "unit": "iter/sec",
            "range": "stddev: 0.0006462909632261046",
            "extra": "mean: 44.12232480000142 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 26335.991951064945,
            "unit": "iter/sec",
            "range": "stddev: 0.000009414102856140538",
            "extra": "mean: 37.97085000094569 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 25931.794195386396,
            "unit": "iter/sec",
            "range": "stddev: 0.000007887878615249507",
            "extra": "mean: 38.56269999928941 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 3892.9857156655985,
            "unit": "iter/sec",
            "range": "stddev: 0.000012249372936749264",
            "extra": "mean: 256.8722499997733 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 468.15714481065555,
            "unit": "iter/sec",
            "range": "stddev: 0.00021632262516966852",
            "extra": "mean: 2.1360349000001833 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 132459.98051144416,
            "unit": "iter/sec",
            "range": "stddev: 0.00000475953295498123",
            "extra": "mean: 7.5494500009654075 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 98981.97043273668,
            "unit": "iter/sec",
            "range": "stddev: 0.000001926912044795282",
            "extra": "mean: 10.102850000137664 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 183313.01612914694,
            "unit": "iter/sec",
            "range": "stddev: 8.292071200426535e-7",
            "extra": "mean: 5.455150000344133 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 88317.76733101475,
            "unit": "iter/sec",
            "range": "stddev: 0.000002735948268705179",
            "extra": "mean: 11.322749999465032 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 7378.388744229899,
            "unit": "iter/sec",
            "range": "stddev: 0.000010892941941245463",
            "extra": "mean: 135.53094512430337 usec\nrounds: 7927"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 3693.7934941646927,
            "unit": "iter/sec",
            "range": "stddev: 0.00001593925717969588",
            "extra": "mean: 270.724392573586 usec\nrounds: 3905"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 15887.83190672908,
            "unit": "iter/sec",
            "range": "stddev: 0.000010396019525706268",
            "extra": "mean: 62.94125000003704 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 10331.971407319556,
            "unit": "iter/sec",
            "range": "stddev: 0.00000615688190478287",
            "extra": "mean: 96.78694999983861 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 347.8001416973642,
            "unit": "iter/sec",
            "range": "stddev: 0.00009111100633818536",
            "extra": "mean: 2.875214469780587 msec\nrounds: 364"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 124.55825063658881,
            "unit": "iter/sec",
            "range": "stddev: 0.00023884978128237933",
            "extra": "mean: 8.028372226562496 msec\nrounds: 128"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 351.9246245559129,
            "unit": "iter/sec",
            "range": "stddev: 0.00011065353013752707",
            "extra": "mean: 2.841517558658708 msec\nrounds: 358"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 400.21668722072076,
            "unit": "iter/sec",
            "range": "stddev: 0.00006629094573955957",
            "extra": "mean: 2.4986464381194002 msec\nrounds: 404"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 387.8658037800526,
            "unit": "iter/sec",
            "range": "stddev: 0.0001165483276418803",
            "extra": "mean: 2.5782113046683306 msec\nrounds: 407"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 55670.29823264174,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012501358363216795",
            "extra": "mean: 17.962899997788405 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 42096.341690067944,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028426900651464505",
            "extra": "mean: 23.75503333193289 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 21675.517503001716,
            "unit": "iter/sec",
            "range": "stddev: 0.00001025898133775558",
            "extra": "mean: 46.13499999995459 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 40185.01179476186,
            "unit": "iter/sec",
            "range": "stddev: 0.00000629527583440164",
            "extra": "mean: 24.884899999714587 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 27002.919015437506,
            "unit": "iter/sec",
            "range": "stddev: 0.000009967179905898863",
            "extra": "mean: 37.033033333481555 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 22579.887643046946,
            "unit": "iter/sec",
            "range": "stddev: 0.000011225313927878467",
            "extra": "mean: 44.28719999888623 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 41265.701597994565,
            "unit": "iter/sec",
            "range": "stddev: 0.000006233879405880712",
            "extra": "mean: 24.23320000085975 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 35135.47066139725,
            "unit": "iter/sec",
            "range": "stddev: 0.000004547774111916586",
            "extra": "mean: 28.461266668008044 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 21279.674506462117,
            "unit": "iter/sec",
            "range": "stddev: 0.000010615584096037802",
            "extra": "mean: 46.993199999197564 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 9939.95503349972,
            "unit": "iter/sec",
            "range": "stddev: 0.000008727145033004913",
            "extra": "mean: 100.60407684237923 usec\nrounds: 10489"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 46530.0992745462,
            "unit": "iter/sec",
            "range": "stddev: 0.0000048275395516185695",
            "extra": "mean: 21.491464999883192 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 36238.05517297225,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024185152610675843",
            "extra": "mean: 27.595299891972097 usec\nrounds: 37967"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a12d20bad06c9f056c5c5ecf94f551bcfba6fe90",
          "message": "fix: record deletions as remove and values as their repr (merges PR #248, addresses #223)\n\n* fix: record deletions as remove and render every value with repr (addresses #223)\n\nDeletions record remove with the removed value, a new key records add, sort\nand reverse record reorder, an update carries old_value, and every data field\nis its repr so ast.literal_eval gives the value back. format_data no longer\nhides None and empty strings.\n\nBREAKING CHANGE: del, dict.pop and slice deletion on a list record action \"remove\" with the removed value, not \"update\".\nBREAKING CHANGE: setdefault of a missing key records action \"add\" with a value.\nBREAKING CHANGE: update() and |= that add only new keys record \"add\"; a call that replaces any key stays \"update\".\nBREAKING CHANGE: sort and reverse record action \"reorder\", not \"update\".\nBREAKING CHANGE: clear on a dict or list records the removed contents in value.\nBREAKING CHANGE: strings in value, old_value, data_pre_change, data_post_change, init_data, removed_items, default and return_value are recorded as their repr, so \"ready\" becomes \"'ready'\".\nBREAKING CHANGE: an update entry now has old_value (and extra[\"old_value\"]) holding the replaced value.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: tidy the change-entry wording (addresses #223)\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T16:19:41Z",
          "tree_id": "00e46bda65762e8f89dcf48b60686dc87083fa7f",
          "url": "https://github.com/endavis/pydatatracker/commit/a12d20bad06c9f056c5c5ecf94f551bcfba6fe90"
        },
        "date": 1798129269230,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 524.3974292690318,
            "unit": "iter/sec",
            "range": "stddev: 0.00007665255747530031",
            "extra": "mean: 1.9069506145251707 msec\nrounds: 537"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 49.76492673289845,
            "unit": "iter/sec",
            "range": "stddev: 0.0007805660919112434",
            "extra": "mean: 20.09447347058833 msec\nrounds: 51"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 524.6467281991522,
            "unit": "iter/sec",
            "range": "stddev: 0.000028667228390031156",
            "extra": "mean: 1.9060444795538818 msec\nrounds: 538"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 46.664497327514816,
            "unit": "iter/sec",
            "range": "stddev: 0.0011368406686955825",
            "extra": "mean: 21.42956760000004 msec\nrounds: 50"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 13031.540236743469,
            "unit": "iter/sec",
            "range": "stddev: 0.00002214962705996429",
            "extra": "mean: 76.73690000054023 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 8709.636821202494,
            "unit": "iter/sec",
            "range": "stddev: 0.000019301807540256304",
            "extra": "mean: 114.81535000008591 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 17019.219804910972,
            "unit": "iter/sec",
            "range": "stddev: 0.0000071574678784389505",
            "extra": "mean: 58.757100000050855 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 9690.908474343116,
            "unit": "iter/sec",
            "range": "stddev: 0.000014862486585423529",
            "extra": "mean: 103.18949999863491 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 14177.841168439549,
            "unit": "iter/sec",
            "range": "stddev: 0.00001582301101991649",
            "extra": "mean: 70.532600000206 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 9487.382492927682,
            "unit": "iter/sec",
            "range": "stddev: 0.000014937951547781746",
            "extra": "mean: 105.40314999900602 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 15043.577482933093,
            "unit": "iter/sec",
            "range": "stddev: 0.000019794098900582013",
            "extra": "mean: 66.47355000062305 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 9607.329239322687,
            "unit": "iter/sec",
            "range": "stddev: 0.000014652271513811893",
            "extra": "mean: 104.08720000008032 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 420.4223344153704,
            "unit": "iter/sec",
            "range": "stddev: 0.00013347195552169906",
            "extra": "mean: 2.378560599998991 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 40.87295910177244,
            "unit": "iter/sec",
            "range": "stddev: 0.0003136945153825153",
            "extra": "mean: 24.466053400000476 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 45116.988350077714,
            "unit": "iter/sec",
            "range": "stddev: 0.000007135557657883788",
            "extra": "mean: 22.164600000351697 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 45787.5457879981,
            "unit": "iter/sec",
            "range": "stddev: 0.000006693983402814461",
            "extra": "mean: 21.839999999784254 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5358.136504422623,
            "unit": "iter/sec",
            "range": "stddev: 0.000009574375260680562",
            "extra": "mean: 186.63204999995742 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 696.0887607839202,
            "unit": "iter/sec",
            "range": "stddev: 0.0000699527058151091",
            "extra": "mean: 1.4365983999997667 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 230728.40958182034,
            "unit": "iter/sec",
            "range": "stddev: 7.281296082225754e-7",
            "extra": "mean: 4.334100000136232 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 116913.93964898812,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012158940876762797",
            "extra": "mean: 8.55330000000265 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 248979.18528739866,
            "unit": "iter/sec",
            "range": "stddev: 6.662335920899494e-7",
            "extra": "mean: 4.01640000085024 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 127607.98826544851,
            "unit": "iter/sec",
            "range": "stddev: 8.188641373874662e-7",
            "extra": "mean: 7.8364999996694 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 14406.23594116631,
            "unit": "iter/sec",
            "range": "stddev: 0.000004250375916660849",
            "extra": "mean: 69.41438444323032 usec\nrounds: 15196"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 6662.854388768617,
            "unit": "iter/sec",
            "range": "stddev: 0.000005758525821020567",
            "extra": "mean: 150.0858253312081 usec\nrounds: 7019"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 32935.68977170493,
            "unit": "iter/sec",
            "range": "stddev: 0.000009650132497145062",
            "extra": "mean: 30.36220000041112 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23002.360042184904,
            "unit": "iter/sec",
            "range": "stddev: 0.000004927251103508782",
            "extra": "mean: 43.47379999991574 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 523.6528007929005,
            "unit": "iter/sec",
            "range": "stddev: 0.000017015189380213414",
            "extra": "mean: 1.909662277153541 msec\nrounds: 534"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 166.61323118988346,
            "unit": "iter/sec",
            "range": "stddev: 0.000033211584894000106",
            "extra": "mean: 6.001924294117637 msec\nrounds: 170"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 523.152139921546,
            "unit": "iter/sec",
            "range": "stddev: 0.000021430667676497586",
            "extra": "mean: 1.91148983955215 msec\nrounds: 536"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 572.0755859623758,
            "unit": "iter/sec",
            "range": "stddev: 0.000020645784748069136",
            "extra": "mean: 1.7480207590361456 msec\nrounds: 581"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 566.0661225152039,
            "unit": "iter/sec",
            "range": "stddev: 0.000019243047692121108",
            "extra": "mean: 1.766578073170491 msec\nrounds: 574"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 97170.39801636976,
            "unit": "iter/sec",
            "range": "stddev: 6.157608917032527e-7",
            "extra": "mean: 10.291199999320117 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 58034.824763055345,
            "unit": "iter/sec",
            "range": "stddev: 0.000004512738410373355",
            "extra": "mean: 17.23103333356827 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 21208.29300872086,
            "unit": "iter/sec",
            "range": "stddev: 0.000010848138489193365",
            "extra": "mean: 47.15136666533226 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 74542.12499591526,
            "unit": "iter/sec",
            "range": "stddev: 0.000004466137324384324",
            "extra": "mean: 13.415233333565386 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 39773.977746178854,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037479260930444026",
            "extra": "mean: 25.142066664329832 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 34217.16264222046,
            "unit": "iter/sec",
            "range": "stddev: 0.000006251746642475207",
            "extra": "mean: 29.225100001895044 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 75511.78108989814,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036642832725603094",
            "extra": "mean: 13.242966667803557 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 43081.78358418433,
            "unit": "iter/sec",
            "range": "stddev: 0.000005282965099324745",
            "extra": "mean: 23.211666667558955 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 36242.47666713906,
            "unit": "iter/sec",
            "range": "stddev: 0.000004297470144147257",
            "extra": "mean: 27.591933332378932 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17636.607464613837,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033029066340491054",
            "extra": "mean: 56.70024702916387 usec\nrounds: 18261"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 83696.43637114899,
            "unit": "iter/sec",
            "range": "stddev: 0.000001980055519129845",
            "extra": "mean: 11.947940000283097 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 50364.98828252985,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014978243911485276",
            "extra": "mean: 19.85506269534606 usec\nrounds: 52141"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e1416755ad9c86c2ac796e81c438125fd8639d83",
          "message": "refactor: store each change once and make entries immutable (merges PR #249, addresses #224)\n\n* refactor: store each change once and make entries immutable (addresses #224)\n\nThe container that makes a change creates one immutable entry. Each ancestor\nrecords a light view of it: the shared entry plus its own uuid,\ntracked_item_uuid, path, tree and location prefix, built from the keys it holds\nwhen first read, so a later move, rename or unlink does not change an old\nentry. A child with two paths to a root still yields two views, and each\nhistory drops its own entries. A change at depth 10 now takes 4.3 KB instead\nof 12.8 KB, and a nested write is up to 30% faster; a flat write is not slower.\n\nEntries cannot be changed: attributes raise AttributeError, extra is a\nread-only dict, stack and tree are read-only lists, and to_dict() returns\ncopies. replace() builds a differing entry, format_detailed() takes the header\nwidth, and entries pickle, copy and deep-copy with the same content.\n\nlock() and unlock() of a subtree record one entry per history for the call:\neach locked node records its own entry, which reaches only the parents the\ncall does not also lock.\n\nBREAKING CHANGE: ChangeLogEntry attributes, extra, tree and stack are\nread-only; assigning to them raises. add_to_tree() is removed and\nheader_column_width and truncated can no longer be set. Build an entry with\nreplace(), pass header_column_width to format_detailed() or format_data(), and\nchange a copy from to_dict().\nBREAKING CHANGE: lock() and unlock() of a subtree no longer add one entry per\nlocked descendant to a parent's history; a history holds one entry for the\ncall. A parent outside the locked subtree gets one view per locked child.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* refactor: let a ChangeLogEntry subclass be an ordinary class (addresses #224)\n\nThe constructor refused a subclass without __slots__ = (). It now builds the fields apart\nand stores them, so any subclass works and can override the actor and stack lookups. The\nerror for a write to a forwarded entry names ChangeLogEntry, not a private class.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T17:05:49Z",
          "tree_id": "d3e3226fe7c6d52d4c11fd1f012597379ebe0b5f",
          "url": "https://github.com/endavis/pydatatracker/commit/e1416755ad9c86c2ac796e81c438125fd8639d83"
        },
        "date": 1798132082182,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 474.3920507414772,
            "unit": "iter/sec",
            "range": "stddev: 0.00002755717850099801",
            "extra": "mean: 2.107961122950932 msec\nrounds: 488"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 46.909602703515944,
            "unit": "iter/sec",
            "range": "stddev: 0.00008579581733148301",
            "extra": "mean: 21.31759687500079 msec\nrounds: 48"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 468.1678989002174,
            "unit": "iter/sec",
            "range": "stddev: 0.000031387689823985554",
            "extra": "mean: 2.135985834033303 msec\nrounds: 476"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 46.3253230446377,
            "unit": "iter/sec",
            "range": "stddev: 0.000084472642657649",
            "extra": "mean: 21.586465765957634 msec\nrounds: 47"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 15084.332733476786,
            "unit": "iter/sec",
            "range": "stddev: 0.000011925934244093205",
            "extra": "mean: 66.29394999890792 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 7907.166700141911,
            "unit": "iter/sec",
            "range": "stddev: 0.000012879100198091833",
            "extra": "mean: 126.46754999892096 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 15821.395431286059,
            "unit": "iter/sec",
            "range": "stddev: 0.00000760698606416943",
            "extra": "mean: 63.205549999878485 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 8419.556609309588,
            "unit": "iter/sec",
            "range": "stddev: 0.00001048832703917219",
            "extra": "mean: 118.77110000000357 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 14966.732694485376,
            "unit": "iter/sec",
            "range": "stddev: 0.000006540093755591771",
            "extra": "mean: 66.81485000186171 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 8276.789069240553,
            "unit": "iter/sec",
            "range": "stddev: 0.000011774792118235263",
            "extra": "mean: 120.81980000147041 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 14860.375625509932,
            "unit": "iter/sec",
            "range": "stddev: 0.000017462196303466524",
            "extra": "mean: 67.29305000092722 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 8125.3547224688655,
            "unit": "iter/sec",
            "range": "stddev: 0.000013011193704698511",
            "extra": "mean: 123.07155000073065 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 391.1476710749025,
            "unit": "iter/sec",
            "range": "stddev: 0.00005061441491778821",
            "extra": "mean: 2.556579200003739 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 38.968638857783,
            "unit": "iter/sec",
            "range": "stddev: 0.0002378639235301707",
            "extra": "mean: 25.661661000003733 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 53175.9325722368,
            "unit": "iter/sec",
            "range": "stddev: 0.000007661796991191843",
            "extra": "mean: 18.805500000240727 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 53708.72148486568,
            "unit": "iter/sec",
            "range": "stddev: 0.000006902424468596717",
            "extra": "mean: 18.618950002036172 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 6098.4497130989885,
            "unit": "iter/sec",
            "range": "stddev: 0.000006209638094105924",
            "extra": "mean: 163.97609999998508 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 777.9066423343928,
            "unit": "iter/sec",
            "range": "stddev: 0.000033599086216670326",
            "extra": "mean: 1.2855013000006466 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 234491.32963061938,
            "unit": "iter/sec",
            "range": "stddev: 6.386873444774523e-7",
            "extra": "mean: 4.264550000954159 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 87216.65489434695,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015648865484055636",
            "extra": "mean: 11.465699999746448 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 247491.05924365032,
            "unit": "iter/sec",
            "range": "stddev: 6.633165052410268e-7",
            "extra": "mean: 4.040550002315513 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 87638.96251926795,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013779974588630508",
            "extra": "mean: 11.410450001392292 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 11845.09801531738,
            "unit": "iter/sec",
            "range": "stddev: 0.0000050446809308065814",
            "extra": "mean: 84.42310892715783 usec\nrounds: 12770"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 6098.00942562677,
            "unit": "iter/sec",
            "range": "stddev: 0.000008175937761588084",
            "extra": "mean: 163.98793937535072 usec\nrounds: 6499"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 31831.978086925406,
            "unit": "iter/sec",
            "range": "stddev: 0.00000825552388220701",
            "extra": "mean: 31.414949999941655 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 25079.910866543083,
            "unit": "iter/sec",
            "range": "stddev: 0.000004259302370469584",
            "extra": "mean: 39.87254999913148 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 107416.98879697143,
            "unit": "iter/sec",
            "range": "stddev: 0.000024326872691307792",
            "extra": "mean: 9.309514362668436 usec\nrounds: 125534"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 75910.76812019898,
            "unit": "iter/sec",
            "range": "stddev: 0.000002567102665337199",
            "extra": "mean: 13.173361629229932 usec\nrounds: 96881"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 40482.387012045874,
            "unit": "iter/sec",
            "range": "stddev: 0.000003929809694478228",
            "extra": "mean: 24.702100686464995 usec\nrounds: 49530"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 27328.94907227579,
            "unit": "iter/sec",
            "range": "stddev: 0.000031544200762547105",
            "extra": "mean: 36.59123508025645 usec\nrounds: 33010"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 785.2660103822592,
            "unit": "iter/sec",
            "range": "stddev: 0.000035384252614404274",
            "extra": "mean: 1.2734538191882399 msec\nrounds: 813"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 72.17437097830997,
            "unit": "iter/sec",
            "range": "stddev: 0.0009037474018299627",
            "extra": "mean: 13.85533377631407 msec\nrounds: 76"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 648.719217113629,
            "unit": "iter/sec",
            "range": "stddev: 0.000022353960471591018",
            "extra": "mean: 1.5414989622927124 msec\nrounds: 663"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 198.235461382659,
            "unit": "iter/sec",
            "range": "stddev: 0.00003763982915224057",
            "extra": "mean: 5.044506129353286 msec\nrounds: 201"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 642.8942621157714,
            "unit": "iter/sec",
            "range": "stddev: 0.00003497814728296447",
            "extra": "mean: 1.5554657413008945 msec\nrounds: 661"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 707.6871739146367,
            "unit": "iter/sec",
            "range": "stddev: 0.00003081540149233848",
            "extra": "mean: 1.413053728907376 msec\nrounds: 723"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 703.5404612538216,
            "unit": "iter/sec",
            "range": "stddev: 0.00004175281080309743",
            "extra": "mean: 1.4213823583335066 msec\nrounds: 720"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 104928.8582254991,
            "unit": "iter/sec",
            "range": "stddev: 5.075273351100827e-7",
            "extra": "mean: 9.530266667449421 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 58442.27948669385,
            "unit": "iter/sec",
            "range": "stddev: 0.000009112482493909506",
            "extra": "mean: 17.110899998821576 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 22412.89787657454,
            "unit": "iter/sec",
            "range": "stddev: 0.000008384138056063073",
            "extra": "mean: 44.61716666478802 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 77468.33482246776,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033665251074908577",
            "extra": "mean: 12.90849999927938 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 48913.78781626807,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019982184439778075",
            "extra": "mean: 20.444133334270493 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 26270.185354084522,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032384964621224374",
            "extra": "mean: 38.06596666606765 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 80260.04255139556,
            "unit": "iter/sec",
            "range": "stddev: 0.000003590959297160498",
            "extra": "mean: 12.459499997892937 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 25226.36457811527,
            "unit": "iter/sec",
            "range": "stddev: 0.000004112811169858889",
            "extra": "mean: 39.64106666671796 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 13408.714144338748,
            "unit": "iter/sec",
            "range": "stddev: 0.000003885059574960974",
            "extra": "mean: 74.57836666778425 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 18217.10930110415,
            "unit": "iter/sec",
            "range": "stddev: 0.00000459419832717408",
            "extra": "mean: 54.89345117665784 usec\nrounds: 19888"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 74177.95068692329,
            "unit": "iter/sec",
            "range": "stddev: 0.000001999034835026211",
            "extra": "mean: 13.481094998439858 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 58782.213411826255,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017879822336099085",
            "extra": "mean: 17.011948716426055 usec\nrounds: 63529"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "aa737f2286992c8f91e2ff9648bea9e176c4c0c9",
          "message": "fix: convert deeply nested input and relink values freed from a cycle (merges PR #250, addresses #228)\n\nfix: convert deeply nested input and relink values freed from a cycle (addresses #228)\n\nM4: auto-convert filled children by recursion and failed with RecursionError past\nabout 140 levels. Conversion now runs from an explicit stack, in the same hook order,\nand forwarding, lock()/unlock(), the argument pre-scan and the conversion back to plain\nvalues no longer recurse per level. A self-referencing plain input raises a clear\nRecursionError instead of looping. A conversion hook that calls the default conversion\nstill gets a complete child.\n\nM18: a value stored while it would close a cycle stayed unlinked for good. It is now\nlinked as soon as a removal in the tree breaks the cycle. ADR-0003 point 4 is amended.\n\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T17:12:47Z",
          "tree_id": "209d1ef622396033084fb0cc8d241c12433c7199",
          "url": "https://github.com/endavis/pydatatracker/commit/aa737f2286992c8f91e2ff9648bea9e176c4c0c9"
        },
        "date": 1798132481202,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 271.2752640537308,
            "unit": "iter/sec",
            "range": "stddev: 0.00005914232671540126",
            "extra": "mean: 3.6862926057347147 msec\nrounds: 279"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 26.848136288196923,
            "unit": "iter/sec",
            "range": "stddev: 0.00041515373220998034",
            "extra": "mean: 37.246533214285854 msec\nrounds: 28"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 266.57724997684136,
            "unit": "iter/sec",
            "range": "stddev: 0.00013979598492431895",
            "extra": "mean: 3.7512578439715845 msec\nrounds: 282"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 26.806793640350918,
            "unit": "iter/sec",
            "range": "stddev: 0.0004948813984246152",
            "extra": "mean: 37.3039765 msec\nrounds: 28"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 9396.182519030062,
            "unit": "iter/sec",
            "range": "stddev: 0.000018025101037194952",
            "extra": "mean: 106.4261999992766 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 5854.752947020029,
            "unit": "iter/sec",
            "range": "stddev: 0.000035334248545750656",
            "extra": "mean: 170.80139999912092 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 8841.033357693332,
            "unit": "iter/sec",
            "range": "stddev: 0.00001342409046068765",
            "extra": "mean: 113.1089499995852 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 5923.8670530595855,
            "unit": "iter/sec",
            "range": "stddev: 0.000011052329005814368",
            "extra": "mean: 168.80864999890832 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 9396.840312422079,
            "unit": "iter/sec",
            "range": "stddev: 0.000011314990508693392",
            "extra": "mean: 106.41875000025891 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 5624.206811053761,
            "unit": "iter/sec",
            "range": "stddev: 0.00001559937706285134",
            "extra": "mean: 177.80285000092988 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 8184.240344977216,
            "unit": "iter/sec",
            "range": "stddev: 0.000024773542559676174",
            "extra": "mean: 122.18604999958416 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 5860.872842179397,
            "unit": "iter/sec",
            "range": "stddev: 0.00001578072512375445",
            "extra": "mean: 170.6230500008843 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 220.17519957120126,
            "unit": "iter/sec",
            "range": "stddev: 0.0002604615681236462",
            "extra": "mean: 4.541837600000065 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 21.935525489027835,
            "unit": "iter/sec",
            "range": "stddev: 0.0012000873503351475",
            "extra": "mean: 45.58814880000028 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 36603.690018434696,
            "unit": "iter/sec",
            "range": "stddev: 0.000010301342963461682",
            "extra": "mean: 27.319649999668627 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 36891.72463308342,
            "unit": "iter/sec",
            "range": "stddev: 0.000008987274255849824",
            "extra": "mean: 27.106349999783674 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 4333.804345620292,
            "unit": "iter/sec",
            "range": "stddev: 0.00000893905936573539",
            "extra": "mean: 230.74415000081672 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 585.6563906518179,
            "unit": "iter/sec",
            "range": "stddev: 0.000034776869423873994",
            "extra": "mean: 1.7074858499999124 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 164674.10995311526,
            "unit": "iter/sec",
            "range": "stddev: 9.036814417530582e-7",
            "extra": "mean: 6.07259999938492 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 75628.37727373825,
            "unit": "iter/sec",
            "range": "stddev: 0.000002078445988298948",
            "extra": "mean: 13.22255000104633 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 180092.56757757658,
            "unit": "iter/sec",
            "range": "stddev: 6.122423061101529e-7",
            "extra": "mean: 5.552700000066579 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 78937.81279475652,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015158588878911206",
            "extra": "mean: 12.66819999941049 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 6858.097594672837,
            "unit": "iter/sec",
            "range": "stddev: 0.000012304401193131198",
            "extra": "mean: 145.8130314122053 usec\nrounds: 7513"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 3241.1562945495607,
            "unit": "iter/sec",
            "range": "stddev: 0.00001352164512870336",
            "extra": "mean: 308.53186613729 usec\nrounds: 3526"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 22675.685543097206,
            "unit": "iter/sec",
            "range": "stddev: 0.000010555564135414055",
            "extra": "mean: 44.10009999915587 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 17120.693182569554,
            "unit": "iter/sec",
            "range": "stddev: 0.0000041622644300428115",
            "extra": "mean: 58.40885000019114 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 77244.58276710747,
            "unit": "iter/sec",
            "range": "stddev: 0.000004221918349019844",
            "extra": "mean: 12.945891662267133 usec\nrounds: 92627"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 49207.83540789122,
            "unit": "iter/sec",
            "range": "stddev: 0.00002995118215989422",
            "extra": "mean: 20.32196685163751 usec\nrounds: 61813"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 27241.856460978455,
            "unit": "iter/sec",
            "range": "stddev: 0.000031150461922413905",
            "extra": "mean: 36.70821779097219 usec\nrounds: 32747"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 18843.3166838857,
            "unit": "iter/sec",
            "range": "stddev: 0.000007447376722824692",
            "extra": "mean: 53.069213704568966 usec\nrounds: 22124"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 502.2838605474175,
            "unit": "iter/sec",
            "range": "stddev: 0.000046868512659725956",
            "extra": "mean: 1.990906096226431 msec\nrounds: 530"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 48.34591625057874,
            "unit": "iter/sec",
            "range": "stddev: 0.0018674302228651382",
            "extra": "mean: 20.684270307691797 msec\nrounds: 52"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 460.6270336911115,
            "unit": "iter/sec",
            "range": "stddev: 0.00007193431978660981",
            "extra": "mean: 2.170953780082701 msec\nrounds: 482"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 138.174977136916,
            "unit": "iter/sec",
            "range": "stddev: 0.00013192776863849213",
            "extra": "mean: 7.2372004014092335 msec\nrounds: 142"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 461.1662424321137,
            "unit": "iter/sec",
            "range": "stddev: 0.00007057450895410116",
            "extra": "mean: 2.1684154389232115 msec\nrounds: 483"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 502.24459447341644,
            "unit": "iter/sec",
            "range": "stddev: 0.00006578221603150052",
            "extra": "mean: 1.9910617476101666 msec\nrounds: 523"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 494.88822713608675,
            "unit": "iter/sec",
            "range": "stddev: 0.0001027572255237112",
            "extra": "mean: 2.020658292453207 msec\nrounds: 530"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 73588.21019238714,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014041522832976417",
            "extra": "mean: 13.589133332440422 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 47402.12646087514,
            "unit": "iter/sec",
            "range": "stddev: 0.000004089101167801125",
            "extra": "mean: 21.096099999340368 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 19712.499761599436,
            "unit": "iter/sec",
            "range": "stddev: 0.000007003991925792868",
            "extra": "mean: 50.72923333386825 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 46266.38022630181,
            "unit": "iter/sec",
            "range": "stddev: 0.000005075093663612536",
            "extra": "mean: 21.613966666696644 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 33722.03599884373,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036266046189856107",
            "extra": "mean: 29.65420000246392 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 19895.535177689948,
            "unit": "iter/sec",
            "range": "stddev: 0.000006469097072472979",
            "extra": "mean: 50.26253333066203 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 49923.28455359938,
            "unit": "iter/sec",
            "range": "stddev: 0.000003434732012577523",
            "extra": "mean: 20.030733332987438 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 34921.20030971504,
            "unit": "iter/sec",
            "range": "stddev: 0.000003831055257073003",
            "extra": "mean: 28.635900001461323 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 24000.230401434193,
            "unit": "iter/sec",
            "range": "stddev: 0.000003901654801791538",
            "extra": "mean: 41.66626666801676 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 12283.615140861066,
            "unit": "iter/sec",
            "range": "stddev: 0.000006567794538416089",
            "extra": "mean: 81.40925847420367 usec\nrounds: 13305"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 53015.28404111396,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027319828842068446",
            "extra": "mean: 18.862485000070706 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 42763.591477726826,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025814529423053286",
            "extra": "mean: 23.3843782863945 usec\nrounds: 46137"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8663ae7615fc7acfd036418220111d235f1a6179",
          "message": "feat: add public tracking_ names, tracking_uuid and tracking_detach_child (merges PR #251, addresses #227)\n\nfeat: add tracking_uuid, tracking_detach_child and tracking_ names, deprecating the old ones (addresses #227)\n\nAdd a read-only tracking_uuid, tracking_detach_child to undo tracking_parent=,\ntracking_lock, tracking_unlock, tracking_last_change and tracking_changes_since,\nand public hook names tracking_convert_item, tracking_fields and\ntracking_record_init. The old names keep working and raise DeprecationWarning\n(hooks once, at class definition), also when a plain mixin defines them. Add\n__all__ to observers, exporters and config.\n\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T17:19:32Z",
          "tree_id": "7ab31045e4d9a51fb597e0177473f91bf863e3da",
          "url": "https://github.com/endavis/pydatatracker/commit/8663ae7615fc7acfd036418220111d235f1a6179"
        },
        "date": 1798132889033,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 375.16212838444613,
            "unit": "iter/sec",
            "range": "stddev: 0.0000304359523449959",
            "extra": "mean: 2.665514251948303 msec\nrounds: 385"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 37.31212017022607,
            "unit": "iter/sec",
            "range": "stddev: 0.00010891192711966416",
            "extra": "mean: 26.80094284210548 msec\nrounds: 38"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 371.14382318721744,
            "unit": "iter/sec",
            "range": "stddev: 0.000029097905054927815",
            "extra": "mean: 2.694373279373065 msec\nrounds: 383"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 36.79943467236687,
            "unit": "iter/sec",
            "range": "stddev: 0.00014317360692033248",
            "extra": "mean: 27.174330499998465 msec\nrounds: 38"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 13252.686319685405,
            "unit": "iter/sec",
            "range": "stddev: 0.000011332424156039011",
            "extra": "mean: 75.45639999904097 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 7831.80724000536,
            "unit": "iter/sec",
            "range": "stddev: 0.000013043681495841449",
            "extra": "mean: 127.68445000688189 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 14295.08777805353,
            "unit": "iter/sec",
            "range": "stddev: 0.000003506481783356945",
            "extra": "mean: 69.95410000456559 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 8239.36339363498,
            "unit": "iter/sec",
            "range": "stddev: 0.000010985513700915385",
            "extra": "mean: 121.36860000282468 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 12679.687014237665,
            "unit": "iter/sec",
            "range": "stddev: 0.000007121547707099906",
            "extra": "mean: 78.86630000228934 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7863.165199274161,
            "unit": "iter/sec",
            "range": "stddev: 0.000011500105145152057",
            "extra": "mean: 127.17524999885654 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 12875.481220749323,
            "unit": "iter/sec",
            "range": "stddev: 0.000019528946100968527",
            "extra": "mean: 77.66700000217952 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7793.6673335578735,
            "unit": "iter/sec",
            "range": "stddev: 0.000012221332806281454",
            "extra": "mean: 128.3092999997848 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 318.13844723515126,
            "unit": "iter/sec",
            "range": "stddev: 0.000047959071479772994",
            "extra": "mean: 3.14328559999808 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 31.550193186571665,
            "unit": "iter/sec",
            "range": "stddev: 0.00028089684917354733",
            "extra": "mean: 31.695526999993714 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 44097.44654161656,
            "unit": "iter/sec",
            "range": "stddev: 0.000009128412955954156",
            "extra": "mean: 22.677049997810172 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 50065.08461728294,
            "unit": "iter/sec",
            "range": "stddev: 0.000007294657216906845",
            "extra": "mean: 19.973999997091596 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 6091.117019416441,
            "unit": "iter/sec",
            "range": "stddev: 0.000005000510539955068",
            "extra": "mean: 164.17350000210718 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 788.8690264846857,
            "unit": "iter/sec",
            "range": "stddev: 0.000023448822989785793",
            "extra": "mean: 1.2676375499950154 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 205975.34453741205,
            "unit": "iter/sec",
            "range": "stddev: 7.014586654704181e-7",
            "extra": "mean: 4.854950005039882 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 88109.99653148063,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017751313822533163",
            "extra": "mean: 11.349449998476757 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 224041.94057981216,
            "unit": "iter/sec",
            "range": "stddev: 7.033257477998476e-7",
            "extra": "mean: 4.4634500014240075 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 89320.8045922224,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027759541487859562",
            "extra": "mean: 11.195600001201456 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 9463.66755114478,
            "unit": "iter/sec",
            "range": "stddev: 0.0000051799846271366524",
            "extra": "mean: 105.66727905388375 usec\nrounds: 10188"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4463.596984753167,
            "unit": "iter/sec",
            "range": "stddev: 0.000011499203516652362",
            "extra": "mean: 224.03456302525015 usec\nrounds: 4760"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 31388.255457763626,
            "unit": "iter/sec",
            "range": "stddev: 0.000007317819486588747",
            "extra": "mean: 31.859049998672617 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23495.302114863774,
            "unit": "iter/sec",
            "range": "stddev: 0.000005180566732808249",
            "extra": "mean: 42.561699999055236 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 104863.59408187185,
            "unit": "iter/sec",
            "range": "stddev: 0.000023742825052678298",
            "extra": "mean: 9.53619803665373 usec\nrounds: 124891"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 68241.7683616247,
            "unit": "iter/sec",
            "range": "stddev: 0.000019582243378531087",
            "extra": "mean: 14.653782045928684 usec\nrounds: 86821"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 37504.80253782648,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032033809181955296",
            "extra": "mean: 26.663251965969508 usec\nrounds: 44506"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 25477.58352703026,
            "unit": "iter/sec",
            "range": "stddev: 0.000032987734057871136",
            "extra": "mean: 39.2501902285614 usec\nrounds: 29801"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 678.701816810854,
            "unit": "iter/sec",
            "range": "stddev: 0.00006830168069456122",
            "extra": "mean: 1.4734010949003955 msec\nrounds: 706"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 63.83262850501578,
            "unit": "iter/sec",
            "range": "stddev: 0.001148966368671877",
            "extra": "mean: 15.665969323532133 msec\nrounds: 68"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 623.9915942399527,
            "unit": "iter/sec",
            "range": "stddev: 0.00002224164343577687",
            "extra": "mean: 1.6025856906262348 msec\nrounds: 640"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 194.9513398354401,
            "unit": "iter/sec",
            "range": "stddev: 0.00008518949586871519",
            "extra": "mean: 5.129485136363297 msec\nrounds: 198"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 622.4632067082845,
            "unit": "iter/sec",
            "range": "stddev: 0.000020476592597714266",
            "extra": "mean: 1.6065206573223965 msec\nrounds: 642"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 681.0667697121646,
            "unit": "iter/sec",
            "range": "stddev: 0.000034776694625460775",
            "extra": "mean: 1.4682848209179613 msec\nrounds: 698"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 677.1938235468073,
            "unit": "iter/sec",
            "range": "stddev: 0.00003576286139150013",
            "extra": "mean: 1.4766821037476288 msec\nrounds: 694"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 99219.14535567314,
            "unit": "iter/sec",
            "range": "stddev: 7.663928978110478e-7",
            "extra": "mean: 10.078699997014459 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 61407.961756899786,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031105124462636138",
            "extra": "mean: 16.284533330690465 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 24165.485245134318,
            "unit": "iter/sec",
            "range": "stddev: 0.000006743249987646791",
            "extra": "mean: 41.38133332958205 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 67652.43789977365,
            "unit": "iter/sec",
            "range": "stddev: 0.000003023963352702533",
            "extra": "mean: 14.781433323681389 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 36231.75278931134,
            "unit": "iter/sec",
            "range": "stddev: 0.000009067111196286873",
            "extra": "mean: 27.60009999557648 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 24625.12353369085,
            "unit": "iter/sec",
            "range": "stddev: 0.000003844049956772343",
            "extra": "mean: 40.60893333720136 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 68852.82022754608,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034401080555867825",
            "extra": "mean: 14.523733329951938 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 23923.69298480759,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025912469155935883",
            "extra": "mean: 41.79956667371698 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 12751.9845280364,
            "unit": "iter/sec",
            "range": "stddev: 0.000005327378574549101",
            "extra": "mean: 78.41916666393445 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16999.63133396777,
            "unit": "iter/sec",
            "range": "stddev: 0.000004184061691974026",
            "extra": "mean: 58.82480510044078 usec\nrounds: 18743"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 73260.15376222457,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015236667321621576",
            "extra": "mean: 13.649985000654397 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 56219.55264931928,
            "unit": "iter/sec",
            "range": "stddev: 0.000001733717645005325",
            "extra": "mean: 17.787405855711807 usec\nrounds: 60147"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "114a8089eba9962975b6ca6cb9220a18e74b2dbc",
          "message": "feat: make TrackedList and TrackedDict generic (merges PR #252, addresses #226)\n\nfeat: make TrackedList and TrackedDict generic with annotations that accept ordinary use (addresses #226)\n\nTrackedList[T] and TrackedDict[K, V] subclass list[T] and dict[K, V], so reads return\nT and V and wrong-typed writes are errors. List data takes any iterable. The builtins'\noverloads are copied for __setitem__, pop, setdefault, update, sort and the dict\nconstructor. The lock, track and merge decorators keep the signature of the method\nthey wrap, which exposed the overrides that had been typed Any.\n\nObservers are Callable[[ChangeLogEntry], object]. disallow_any_generics is on for\npydatatracker.* and tests/typed_usage.py, checked by doit code_type_check, pins the\ninferred types. Older tests that build untyped containers keep their codes disabled in\na named mypy override. __orig_class__ is no longer copied or pickled.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T17:25:15Z",
          "tree_id": "a8ac4f4247f4c12caa36e2de81e5e41b36376ce9",
          "url": "https://github.com/endavis/pydatatracker/commit/114a8089eba9962975b6ca6cb9220a18e74b2dbc"
        },
        "date": 1798133227363,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 441.83831639206346,
            "unit": "iter/sec",
            "range": "stddev: 0.000040992176060368585",
            "extra": "mean: 2.2632713436121596 msec\nrounds: 454"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 44.103832337023334,
            "unit": "iter/sec",
            "range": "stddev: 0.00018328798042040805",
            "extra": "mean: 22.673766586958056 msec\nrounds: 46"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 436.7300550581221,
            "unit": "iter/sec",
            "range": "stddev: 0.00006665843243347316",
            "extra": "mean: 2.289743946903117 msec\nrounds: 452"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 42.852997692239924,
            "unit": "iter/sec",
            "range": "stddev: 0.000496363666122511",
            "extra": "mean: 23.335590363637174 msec\nrounds: 44"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 14241.940663215475,
            "unit": "iter/sec",
            "range": "stddev: 0.000013547269483357666",
            "extra": "mean: 70.21515000289469 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 10423.83848463458,
            "unit": "iter/sec",
            "range": "stddev: 0.00000777048164534733",
            "extra": "mean: 95.93395000067062 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 15912.861172576466,
            "unit": "iter/sec",
            "range": "stddev: 0.000005193637836550562",
            "extra": "mean: 62.84224999859589 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 10785.584203842907,
            "unit": "iter/sec",
            "range": "stddev: 0.000016425571733951574",
            "extra": "mean: 92.71635000018819 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 14545.126618716595,
            "unit": "iter/sec",
            "range": "stddev: 0.000009164811869348192",
            "extra": "mean: 68.75155000116706 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 10533.162344958688,
            "unit": "iter/sec",
            "range": "stddev: 0.000004788079439177162",
            "extra": "mean: 94.93825000035372 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 14122.468635302854,
            "unit": "iter/sec",
            "range": "stddev: 0.000022134306007031846",
            "extra": "mean: 70.80915000230448 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 10046.015775395997,
            "unit": "iter/sec",
            "range": "stddev: 0.00000618209413953257",
            "extra": "mean: 99.5419499986383 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 368.08131357949185,
            "unit": "iter/sec",
            "range": "stddev: 0.0000850434030144784",
            "extra": "mean: 2.7167909999974427 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 36.79451349649785,
            "unit": "iter/sec",
            "range": "stddev: 0.0003254034836947723",
            "extra": "mean: 27.17796500000418 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 44244.16585484669,
            "unit": "iter/sec",
            "range": "stddev: 0.000006476122892126016",
            "extra": "mean: 22.601849999404067 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 44685.8473244944,
            "unit": "iter/sec",
            "range": "stddev: 0.0000056056150001549515",
            "extra": "mean: 22.378449998683436 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5459.680532190092,
            "unit": "iter/sec",
            "range": "stddev: 0.000007912963488741704",
            "extra": "mean: 183.1609000021217 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 717.6070560287513,
            "unit": "iter/sec",
            "range": "stddev: 0.00003946837911666543",
            "extra": "mean: 1.3935203000009722 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 237292.96198158053,
            "unit": "iter/sec",
            "range": "stddev: 5.951177351692832e-7",
            "extra": "mean: 4.214199998386903 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 142197.95378357507,
            "unit": "iter/sec",
            "range": "stddev: 8.72387980986339e-7",
            "extra": "mean: 7.032449999400114 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 234562.83353109017,
            "unit": "iter/sec",
            "range": "stddev: 6.007700227258451e-7",
            "extra": "mean: 4.263249999780783 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 141012.89562170766,
            "unit": "iter/sec",
            "range": "stddev: 8.653646328730457e-7",
            "extra": "mean: 7.091550000382085 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 10707.348024582245,
            "unit": "iter/sec",
            "range": "stddev: 0.000021230099970626563",
            "extra": "mean: 93.39380747727361 usec\nrounds: 12518"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 5405.3908088713715,
            "unit": "iter/sec",
            "range": "stddev: 0.000012218916374489452",
            "extra": "mean: 185.0004995677263 usec\nrounds: 5783"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 29204.41337319167,
            "unit": "iter/sec",
            "range": "stddev: 0.000014263909306336791",
            "extra": "mean: 34.24139999737008 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 20773.005064558212,
            "unit": "iter/sec",
            "range": "stddev: 0.000009486142182754145",
            "extra": "mean: 48.13939999976924 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 85715.35008465963,
            "unit": "iter/sec",
            "range": "stddev: 0.000002652390057668363",
            "extra": "mean: 11.666521795831395 usec\nrounds: 94376"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 66469.97097841099,
            "unit": "iter/sec",
            "range": "stddev: 0.00002195099794694587",
            "extra": "mean: 15.044387492282697 usec\nrounds: 74466"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 36990.44124426146,
            "unit": "iter/sec",
            "range": "stddev: 0.000002730143033480216",
            "extra": "mean: 27.034011121863426 usec\nrounds: 42079"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 23721.11576182357,
            "unit": "iter/sec",
            "range": "stddev: 0.000004127477431398069",
            "extra": "mean: 42.15653302486664 usec\nrounds: 25950"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 546.8155202931939,
            "unit": "iter/sec",
            "range": "stddev: 0.000028872715622128573",
            "extra": "mean: 1.8287703309222378 msec\nrounds: 553"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 53.258073955242814,
            "unit": "iter/sec",
            "range": "stddev: 0.0015030767149579306",
            "extra": "mean: 18.77649576363545 msec\nrounds: 55"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 514.3695426256585,
            "unit": "iter/sec",
            "range": "stddev: 0.000018496240939302835",
            "extra": "mean: 1.9441275525284507 msec\nrounds: 514"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 166.694885706231,
            "unit": "iter/sec",
            "range": "stddev: 0.00006748046690831268",
            "extra": "mean: 5.998984286550432 msec\nrounds: 171"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 516.1077824483598,
            "unit": "iter/sec",
            "range": "stddev: 0.00007679303083990323",
            "extra": "mean: 1.9375797730778397 msec\nrounds: 520"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 556.602316609551,
            "unit": "iter/sec",
            "range": "stddev: 0.000036267156842251064",
            "extra": "mean: 1.7966148723406883 msec\nrounds: 564"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 548.010847100558,
            "unit": "iter/sec",
            "range": "stddev: 0.00006845311108998614",
            "extra": "mean: 1.824781398563273 msec\nrounds: 557"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 103621.21610541058,
            "unit": "iter/sec",
            "range": "stddev: 4.764189503839866e-7",
            "extra": "mean: 9.650533332698311 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 68707.74474991598,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010605155061747444",
            "extra": "mean: 14.554399997261196 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 37621.470330295175,
            "unit": "iter/sec",
            "range": "stddev: 0.000004497514529332629",
            "extra": "mean: 26.580566661020082 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 65541.39375849767,
            "unit": "iter/sec",
            "range": "stddev: 0.000007127930663461494",
            "extra": "mean: 15.257533333586554 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 38541.98249332257,
            "unit": "iter/sec",
            "range": "stddev: 0.000004644374246581941",
            "extra": "mean: 25.94573333567496 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 27785.367300990107,
            "unit": "iter/sec",
            "range": "stddev: 0.0000057401719922530415",
            "extra": "mean: 35.9901666646086 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 75345.26969029309,
            "unit": "iter/sec",
            "range": "stddev: 0.000004448589243348919",
            "extra": "mean: 13.27223333476013 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 41763.4767241635,
            "unit": "iter/sec",
            "range": "stddev: 0.000003733324648734641",
            "extra": "mean: 23.944366667668266 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 30489.911906338348,
            "unit": "iter/sec",
            "range": "stddev: 0.000004939705750849758",
            "extra": "mean: 32.79773333133562 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17134.80989037801,
            "unit": "iter/sec",
            "range": "stddev: 0.000003983023440696613",
            "extra": "mean: 58.36072920549567 usec\nrounds: 17733"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 82529.76848668873,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013887901907629848",
            "extra": "mean: 12.116840000118145 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 47322.20460974448,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017727742831652404",
            "extra": "mean: 21.131728926130425 usec\nrounds: 48662"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5d6af01223085ecfd9c6af29ea4cd5c47e6f3404",
          "message": "docs: run the documented examples in the tests and correct the wrong ones (merges PR #253, addresses #229)\n\n* docs: run the documented examples in the tests and correct the wrong ones (addresses #229)\n\nA test now runs every python block of README.md, docs/index.md, the installation page and\ndocs/usage/*.md, one namespace per page, each page in a temporary directory, with\nDeprecationWarning as an error and a marker for blocks that cannot run.\n\nCorrects the first usage example, the debugging cookbook (JSON observer, telemetry observer,\nbenchmark and cli commands, when frame inspection runs), the ChangeLogEntry type argument, the\ntracking_changes docstring, the package docstring and the architecture page. Documents that a\nfailed update, |=, extend or += changes nothing.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: tidy the corrected examples and the package docstring (addresses #229)\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T17:29:32Z",
          "tree_id": "8c4ca94a091bfba91da1c7cebe8d6ea978836bc6",
          "url": "https://github.com/endavis/pydatatracker/commit/5d6af01223085ecfd9c6af29ea4cd5c47e6f3404"
        },
        "date": 1798133493788,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 370.75527107048987,
            "unit": "iter/sec",
            "range": "stddev: 0.000029190688035999807",
            "extra": "mean: 2.697196986876756 msec\nrounds: 381"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 37.049020192349175,
            "unit": "iter/sec",
            "range": "stddev: 0.00009532429277403369",
            "extra": "mean: 26.991267105263567 msec\nrounds: 38"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 365.6346400430769,
            "unit": "iter/sec",
            "range": "stddev: 0.00010708387705315133",
            "extra": "mean: 2.734970624999278 msec\nrounds: 376"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 36.4043298928247,
            "unit": "iter/sec",
            "range": "stddev: 0.00009016256766065361",
            "extra": "mean: 27.46925991891696 msec\nrounds: 37"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 13194.648778142662,
            "unit": "iter/sec",
            "range": "stddev: 0.000010279759655040093",
            "extra": "mean: 75.78830000056769 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 8047.405657367898,
            "unit": "iter/sec",
            "range": "stddev: 0.000012697267485611401",
            "extra": "mean: 124.26364999811311 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 14137.872533721034,
            "unit": "iter/sec",
            "range": "stddev: 0.000004373350730874844",
            "extra": "mean: 70.7319999960987 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 8066.9882705542805,
            "unit": "iter/sec",
            "range": "stddev: 0.000013523021254083025",
            "extra": "mean: 123.96200000068801 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 12493.862390676064,
            "unit": "iter/sec",
            "range": "stddev: 0.000009805550962554453",
            "extra": "mean: 80.0392999963151 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7426.741691253343,
            "unit": "iter/sec",
            "range": "stddev: 0.000012510542044480244",
            "extra": "mean: 134.64855000648868 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 12749.930512864168,
            "unit": "iter/sec",
            "range": "stddev: 0.000015380171086708004",
            "extra": "mean: 78.43180000008942 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7450.154739985771,
            "unit": "iter/sec",
            "range": "stddev: 0.000014976921247618476",
            "extra": "mean: 134.22539999510263 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 314.6005683320443,
            "unit": "iter/sec",
            "range": "stddev: 0.00004846888663381967",
            "extra": "mean: 3.178633800001762 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 31.76852042951119,
            "unit": "iter/sec",
            "range": "stddev: 0.00011698089308573553",
            "extra": "mean: 31.47770140000148 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 50923.49762730161,
            "unit": "iter/sec",
            "range": "stddev: 0.00000768136064866596",
            "extra": "mean: 19.637300000852065 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 47148.683367841135,
            "unit": "iter/sec",
            "range": "stddev: 0.000006414886057969839",
            "extra": "mean: 21.20950000232824 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5992.852324899637,
            "unit": "iter/sec",
            "range": "stddev: 0.000004395760798223059",
            "extra": "mean: 166.8654500036837 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 786.1458460915802,
            "unit": "iter/sec",
            "range": "stddev: 0.000027596037590962462",
            "extra": "mean: 1.2720286000003966 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 215299.1582343044,
            "unit": "iter/sec",
            "range": "stddev: 7.116601806117699e-7",
            "extra": "mean: 4.644699998834767 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 89587.27142157932,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016839656232774414",
            "extra": "mean: 11.162300002354186 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 225578.32663455312,
            "unit": "iter/sec",
            "range": "stddev: 5.885964088944678e-7",
            "extra": "mean: 4.433049996066529 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 95652.58976856506,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011988849876062144",
            "extra": "mean: 10.454500002765599 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 9345.574586718021,
            "unit": "iter/sec",
            "range": "stddev: 0.000005831878525423578",
            "extra": "mean: 107.00251661585422 usec\nrounds: 10141"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4424.59128275433,
            "unit": "iter/sec",
            "range": "stddev: 0.00000894455454961586",
            "extra": "mean: 226.00957604777793 usec\nrounds: 4701"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 31532.312737171786,
            "unit": "iter/sec",
            "range": "stddev: 0.000007159876532203395",
            "extra": "mean: 31.713500000307704 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23754.60542269554,
            "unit": "iter/sec",
            "range": "stddev: 0.000002691872933559263",
            "extra": "mean: 42.09710000253608 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 101963.5758717006,
            "unit": "iter/sec",
            "range": "stddev: 0.000003042167926817214",
            "extra": "mean: 9.80742379276975 usec\nrounds: 118204"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 65725.53928949549,
            "unit": "iter/sec",
            "range": "stddev: 0.00001985081587904618",
            "extra": "mean: 15.214785771409014 usec\nrounds: 84984"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 36798.59947804836,
            "unit": "iter/sec",
            "range": "stddev: 0.000003187914329948654",
            "extra": "mean: 27.174947258428535 usec\nrounds: 44443"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 24938.417794950314,
            "unit": "iter/sec",
            "range": "stddev: 0.000039051122748678486",
            "extra": "mean: 40.098774838975 usec\nrounds: 29943"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 665.1711523677932,
            "unit": "iter/sec",
            "range": "stddev: 0.00003873309320556082",
            "extra": "mean: 1.503372472543833 msec\nrounds: 692"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 62.726439774586545,
            "unit": "iter/sec",
            "range": "stddev: 0.0011891942796982153",
            "extra": "mean: 15.942240681817674 msec\nrounds: 66"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 615.1873750534338,
            "unit": "iter/sec",
            "range": "stddev: 0.00002537727625596837",
            "extra": "mean: 1.6255210047396407 msec\nrounds: 633"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 194.41801943896127,
            "unit": "iter/sec",
            "range": "stddev: 0.00002499791451075325",
            "extra": "mean: 5.143556152283283 msec\nrounds: 197"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 606.1137249606911,
            "unit": "iter/sec",
            "range": "stddev: 0.00001779330229812449",
            "extra": "mean: 1.6498553964684666 msec\nrounds: 623"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 662.5618160768745,
            "unit": "iter/sec",
            "range": "stddev: 0.00001758778897432968",
            "extra": "mean: 1.5092931342182474 msec\nrounds: 678"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 666.7116643192569,
            "unit": "iter/sec",
            "range": "stddev: 0.0000181004951403819",
            "extra": "mean: 1.4998987621148727 msec\nrounds: 681"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 98992.91210995073,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010653613586098603",
            "extra": "mean: 10.101733333082544 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 62556.43110843182,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026346023565886496",
            "extra": "mean: 15.985566668064168 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 23473.737583153637,
            "unit": "iter/sec",
            "range": "stddev: 0.000007043344350531205",
            "extra": "mean: 42.60079999861925 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 66039.43874985685,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028521171648112083",
            "extra": "mean: 15.14246666734683 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 39992.6413554641,
            "unit": "iter/sec",
            "range": "stddev: 0.0000033659300570579704",
            "extra": "mean: 25.00459999907889 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 22814.503636905465,
            "unit": "iter/sec",
            "range": "stddev: 0.000003739921165983782",
            "extra": "mean: 43.83176666541052 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 69122.35346155152,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026296540811374813",
            "extra": "mean: 14.46710000341985 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 23275.96841656049,
            "unit": "iter/sec",
            "range": "stddev: 0.000004057623957108918",
            "extra": "mean: 42.962766665747644 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 12620.658756260656,
            "unit": "iter/sec",
            "range": "stddev: 0.000005327709679604505",
            "extra": "mean: 79.23516666702805 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16781.349857800273,
            "unit": "iter/sec",
            "range": "stddev: 0.000004392588386251801",
            "extra": "mean: 59.58996198003595 usec\nrounds: 18464"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 71155.38556798204,
            "unit": "iter/sec",
            "range": "stddev: 0.000002036833820151404",
            "extra": "mean: 14.053750001039589 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 54619.4555174174,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017515669143735637",
            "extra": "mean: 18.308494482906617 usec\nrounds: 58817"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "452ac9ef0760de56c585f5ef7daf1bcacf85bd03",
          "message": "refactor: split TrackBase into private modules and mixins (merges PR #254, addresses #221)\n\nrefactor: split TrackBase into private modules and mixins (addresses #221)\n\nMoves the 3,359 lines of types/_trackbase.py into private modules, one job each:\n_state (per-thread call state), _locks (lock groups, tree-lock hold, check_lock, deferred links,\nlink-time lock acquisition), _lockstate (tracking_lock and unlock), _pipeline (_run_tracked,\n_ChangeScope, _Delivery), _children (child links and counts), _conversion (conversion and the\npopulator), _observers, _history, _lifecycle (runtime state, copy, pickle), _deprecated and\n_members (type-checking declarations, empty at run time). TrackBase composes the mixins.\n\nCode is moved, not changed: every function and method has the same ast.dump as before, docstrings\nincluded. _trackbase.py keeps TrackBase, __init__ and the methods that name TrackBase at run\ntime, and re-exports every name it exported, except the ones that are rebound or patched:\n_deferred_total and _acquire_node_lock live in _locks next to the code that reads them, and\nMAX_OBSERVER_CHAIN and MAX_OBSERVER_REACTIONS in _pipeline.\n\nTests: private import paths for those names move to _locks and _pipeline, and the two MRO tests\nskip the private mixin classes when they list the MRO.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T17:57:04Z",
          "tree_id": "254dc726192dca77b949b7f988ecb8d54266eeed",
          "url": "https://github.com/endavis/pydatatracker/commit/452ac9ef0760de56c585f5ef7daf1bcacf85bd03"
        },
        "date": 1798135140205,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 445.2036728669828,
            "unit": "iter/sec",
            "range": "stddev: 0.00012279502938731437",
            "extra": "mean: 2.246162960786665 msec\nrounds: 459"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 43.27450697188563,
            "unit": "iter/sec",
            "range": "stddev: 0.000572604535400942",
            "extra": "mean: 23.108293311109822 msec\nrounds: 45"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 441.0835460442514,
            "unit": "iter/sec",
            "range": "stddev: 0.00010163225117672968",
            "extra": "mean: 2.267144192904615 msec\nrounds: 451"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 41.21356110722454,
            "unit": "iter/sec",
            "range": "stddev: 0.0012371545785716438",
            "extra": "mean: 24.263858136362416 msec\nrounds: 44"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 13677.832338123386,
            "unit": "iter/sec",
            "range": "stddev: 0.000017245876038392983",
            "extra": "mean: 73.11099999469661 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 9328.10151267709,
            "unit": "iter/sec",
            "range": "stddev: 0.00001001309324756313",
            "extra": "mean: 107.20294999373436 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 15810.539145357232,
            "unit": "iter/sec",
            "range": "stddev: 0.000006758061232243764",
            "extra": "mean: 63.24895000773268 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 10350.740000101605,
            "unit": "iter/sec",
            "range": "stddev: 0.0000066585083876856705",
            "extra": "mean: 96.61145000166016 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 14187.86866258011,
            "unit": "iter/sec",
            "range": "stddev: 0.000011730476114825265",
            "extra": "mean: 70.4827500015881 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 9462.622404316717,
            "unit": "iter/sec",
            "range": "stddev: 0.000005532384114858303",
            "extra": "mean: 105.67895000690442 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 12965.594497816688,
            "unit": "iter/sec",
            "range": "stddev: 0.000023240563342418583",
            "extra": "mean: 77.12720000370155 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 9223.479843168112,
            "unit": "iter/sec",
            "range": "stddev: 0.000008513470116170422",
            "extra": "mean: 108.41895000623936 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 356.57142596468805,
            "unit": "iter/sec",
            "range": "stddev: 0.00006342758419110988",
            "extra": "mean: 2.8044871999895804 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 35.56831538043138,
            "unit": "iter/sec",
            "range": "stddev: 0.000691141808086228",
            "extra": "mean: 28.114910400006465 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 43258.39538054501,
            "unit": "iter/sec",
            "range": "stddev: 0.000007305782046063995",
            "extra": "mean: 23.116899996011853 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 44096.76593806133,
            "unit": "iter/sec",
            "range": "stddev: 0.0000063303168152350846",
            "extra": "mean: 22.677400002635295 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5411.198312939531,
            "unit": "iter/sec",
            "range": "stddev: 0.000009076206340237173",
            "extra": "mean: 184.80194998744537 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 697.0287754352883,
            "unit": "iter/sec",
            "range": "stddev: 0.00004856090253353033",
            "extra": "mean: 1.4346610000075088 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 234554.58141939002,
            "unit": "iter/sec",
            "range": "stddev: 5.45080627204957e-7",
            "extra": "mean: 4.26339998966796 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 123235.42293384907,
            "unit": "iter/sec",
            "range": "stddev: 9.499484540796119e-7",
            "extra": "mean: 8.114549990523301 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 250403.7761875916,
            "unit": "iter/sec",
            "range": "stddev: 5.247943380321779e-7",
            "extra": "mean: 3.9935499984267153 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 139116.88597953875,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015239134378641617",
            "extra": "mean: 7.1882000014511505 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 11980.342817132838,
            "unit": "iter/sec",
            "range": "stddev: 0.000005222802397530662",
            "extra": "mean: 83.47006552850232 usec\nrounds: 12712"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 5471.562359766253,
            "unit": "iter/sec",
            "range": "stddev: 0.000009221049975050747",
            "extra": "mean: 182.76315506394417 usec\nrounds: 5746"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 31222.485188685845,
            "unit": "iter/sec",
            "range": "stddev: 0.000015185588340415482",
            "extra": "mean: 32.02819999614803 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23434.982570162603,
            "unit": "iter/sec",
            "range": "stddev: 0.000003984824084096658",
            "extra": "mean: 42.67125000012584 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 83472.55915297964,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034269702527872083",
            "extra": "mean: 11.979984921359682 usec\nrounds: 93310"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 66004.55764025933,
            "unit": "iter/sec",
            "range": "stddev: 0.00002127959910791984",
            "extra": "mean: 15.150468933527893 usec\nrounds: 74405"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 36635.21684581885,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027934480367716135",
            "extra": "mean: 27.29613978289115 usec\nrounds: 41450"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 23761.604602788782,
            "unit": "iter/sec",
            "range": "stddev: 0.0000063227000389678",
            "extra": "mean: 42.0846999483627 usec\nrounds: 27082"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 541.8652741866999,
            "unit": "iter/sec",
            "range": "stddev: 0.00010139199975085174",
            "extra": "mean: 1.8454771834215187 msec\nrounds: 567"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 54.20578006124677,
            "unit": "iter/sec",
            "range": "stddev: 0.0014933141247337254",
            "extra": "mean: 18.448217125002284 msec\nrounds: 56"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 506.99749122200194,
            "unit": "iter/sec",
            "range": "stddev: 0.00001839278017438565",
            "extra": "mean: 1.9723963477407511 msec\nrounds: 509"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 165.84378751424765,
            "unit": "iter/sec",
            "range": "stddev: 0.00003302501463910237",
            "extra": "mean: 6.02977063529793 msec\nrounds: 170"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 505.33129540167323,
            "unit": "iter/sec",
            "range": "stddev: 0.0000321469893727439",
            "extra": "mean: 1.9788998011792025 msec\nrounds: 508"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 541.1431477749722,
            "unit": "iter/sec",
            "range": "stddev: 0.00008535579710142924",
            "extra": "mean: 1.8479398734174453 msec\nrounds: 553"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 538.010028760727,
            "unit": "iter/sec",
            "range": "stddev: 0.000015742769290860854",
            "extra": "mean: 1.8587014117625997 msec\nrounds: 544"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 100333.44150555549,
            "unit": "iter/sec",
            "range": "stddev: 3.9237294222544824e-7",
            "extra": "mean: 9.96676666318308 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 67276.94328210507,
            "unit": "iter/sec",
            "range": "stddev: 0.000002084147444044913",
            "extra": "mean: 14.863933336073387 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 38412.48866256972,
            "unit": "iter/sec",
            "range": "stddev: 0.000004956156584597069",
            "extra": "mean: 26.033200003894308 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 65305.83814465217,
            "unit": "iter/sec",
            "range": "stddev: 0.000007209793249796206",
            "extra": "mean: 15.312566661881043 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 36632.586175532124,
            "unit": "iter/sec",
            "range": "stddev: 0.000004017928910808928",
            "extra": "mean: 27.29809998148388 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 26870.668782656165,
            "unit": "iter/sec",
            "range": "stddev: 0.0000052440084783436715",
            "extra": "mean: 37.215300001965566 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 76253.02793459421,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035614015471441783",
            "extra": "mean: 13.114233324055627 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 42628.16868222898,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029698518936741552",
            "extra": "mean: 23.458666673074426 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 32087.998122782952,
            "unit": "iter/sec",
            "range": "stddev: 0.000005593643618450638",
            "extra": "mean: 31.164300003183598 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17143.508210181197,
            "unit": "iter/sec",
            "range": "stddev: 0.00000363355715876727",
            "extra": "mean: 58.33111798004795 usec\nrounds: 17469"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 81729.59434919585,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017976304634695964",
            "extra": "mean: 12.235470002792681 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 46076.62346428409,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015229059642495561",
            "extra": "mean: 21.70297918585857 usec\nrounds: 48284"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fa9d3954ad28463f1d222354f795878eb8de7eae",
          "message": "docs: rework the performance page and move the package tests (merges PR #255, addresses #230)\n\n* refactor: move the package's own tests to tests/package (addresses #230)\n\nThe 45 test modules that import pydatatracker, tests/typed_usage.py and\ntests/test_doc_examples.py (which runs the documented examples against the\npackage) move to tests/package/ with git mv. The tests of tools/, workflows,\nhooks, agent config and docs stay in tests/, as do tests/benchmarks/ (named\nby doit benchmark_*, the benchmark workflow and the mutation check) and\ntests/test_examples.py (examples/ is not shipped).\n\n- [tool.mutmut] selects the directory tests/package instead of 46 files.\n- the sdist ships tests/package, tests/benchmarks and tests/conftest.py\n  instead of all of tests/ minus tests/template.\n- tests/test_mutmut_config.py, tests/test_package_coverage_gate.py, the docs,\n  ADR-0005 and the changelog name the new paths; test_doc_examples.py reads\n  the repository root one level higher.\n\nThe same tests are collected before and after (7,935 test ids, plus one new\ntest that pins the mutmut selection), and mutmut's selection covers the same\n2,032 tests.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: rework the performance page from a script in the repository (addresses #230)\n\nscripts/benchmark.py now prints every table of docs/usage/performance.md in\none run of under a minute per Python version: reads, flat writes, writes\nagainst container size and depth, storing a child, overwriting a large\nvalue, deleting at the front of a list, locking a tree, construction with\nand without auto-convert and the init entry, history memory with and\nwithout tracking_max_changes, observers, snapshots, stack capture and\nactors. Each figure is the minimum of nine repeats.\n\nThe page states the figures for Python 3.12 and 3.14 and no longer says\nthat reads run at standard-library speed: d[k], l[i] and attribute reads\nare 1.25 to 5 times a plain read; len() and iteration match. A section\nlists what grows with the size or the depth of what is tracked.\ntests/test_benchmark_script.py runs the script with --quick and checks that\nevery table it prints has a section on the page.\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: correct the stack row and the ancestor wording on the performance page (addresses #230)\n\nThe \"snapshots and stack\" case ran under tracking_actor, which turns stack\ncapture off, so it measured snapshots only. Ancestors store a view of the\none entry, not an entry of their own. The environment line no longer names\nthe kernel build.\n\nAddresses #230\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n* docs: measure the performance page again after the module split (addresses #230)\n\nBoth tables come from one run of scripts/benchmark.py per Python version on\nthe split modules, and the summary is adjusted to them.\n\nAddresses #230\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\n---------\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T18:02:30Z",
          "tree_id": "7dc166214f483fff1d72943c975b052856316379",
          "url": "https://github.com/endavis/pydatatracker/commit/fa9d3954ad28463f1d222354f795878eb8de7eae"
        },
        "date": 1798135470464,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 275.92533341974155,
            "unit": "iter/sec",
            "range": "stddev: 0.00009440089401298038",
            "extra": "mean: 3.6241688561404612 msec\nrounds: 285"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 26.877642617353295,
            "unit": "iter/sec",
            "range": "stddev: 0.0009123264522221058",
            "extra": "mean: 37.20564389655063 msec\nrounds: 29"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 275.68325637810625,
            "unit": "iter/sec",
            "range": "stddev: 0.00008446874941610647",
            "extra": "mean: 3.627351233215541 msec\nrounds: 283"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 27.475869219729624,
            "unit": "iter/sec",
            "range": "stddev: 0.000359153130268425",
            "extra": "mean: 36.395572857142916 msec\nrounds: 28"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 10124.890524545815,
            "unit": "iter/sec",
            "range": "stddev: 0.000012227510434620886",
            "extra": "mean: 98.76650000073539 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 6360.793089170089,
            "unit": "iter/sec",
            "range": "stddev: 0.00001209070350047062",
            "extra": "mean: 157.21309999889854 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 10409.363847267234,
            "unit": "iter/sec",
            "range": "stddev: 0.000011296227639697152",
            "extra": "mean: 96.06735000069477 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 6659.709490160335,
            "unit": "iter/sec",
            "range": "stddev: 0.000011079231676012435",
            "extra": "mean: 150.15669999982606 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 9827.56553501856,
            "unit": "iter/sec",
            "range": "stddev: 0.000006806010565828975",
            "extra": "mean: 101.7546000010583 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 6462.515792749502,
            "unit": "iter/sec",
            "range": "stddev: 0.000010460920752943712",
            "extra": "mean: 154.73850000056188 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 9677.09002161463,
            "unit": "iter/sec",
            "range": "stddev: 0.00001595141268817058",
            "extra": "mean: 103.33684999999093 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 6214.210034049797,
            "unit": "iter/sec",
            "range": "stddev: 0.000012854640491719599",
            "extra": "mean: 160.9215000009101 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 231.52205143344773,
            "unit": "iter/sec",
            "range": "stddev: 0.0000783368727688487",
            "extra": "mean: 4.319243000001904 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 23.35967574378157,
            "unit": "iter/sec",
            "range": "stddev: 0.0005261107090219849",
            "extra": "mean: 42.8088133999978 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 34542.91093104115,
            "unit": "iter/sec",
            "range": "stddev: 0.000009080570556889784",
            "extra": "mean: 28.949500000052808 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 32384.31109513659,
            "unit": "iter/sec",
            "range": "stddev: 0.00000942102280339187",
            "extra": "mean: 30.87915000143937 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 4356.615084347921,
            "unit": "iter/sec",
            "range": "stddev: 0.000007832188172881537",
            "extra": "mean: 229.535999999797 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 593.0870778451231,
            "unit": "iter/sec",
            "range": "stddev: 0.0000600863864036091",
            "extra": "mean: 1.686093050000892 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 164686.3137567703,
            "unit": "iter/sec",
            "range": "stddev: 8.543246812228448e-7",
            "extra": "mean: 6.0721499995253225 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 82131.47606780486,
            "unit": "iter/sec",
            "range": "stddev: 0.000001300513195366555",
            "extra": "mean: 12.175599999864062 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 179140.84059657223,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010182216485418199",
            "extra": "mean: 5.5821999978888925 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 86781.07304746167,
            "unit": "iter/sec",
            "range": "stddev: 0.000001010044649971424",
            "extra": "mean: 11.523250000067264 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 6975.375688567898,
            "unit": "iter/sec",
            "range": "stddev: 0.000007726567433676518",
            "extra": "mean: 143.361453869635 usec\nrounds: 7533"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 3294.8185099746324,
            "unit": "iter/sec",
            "range": "stddev: 0.00001641177050344817",
            "extra": "mean: 303.5068538593645 usec\nrounds: 3524"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 22257.215510309452,
            "unit": "iter/sec",
            "range": "stddev: 0.000010693953352704901",
            "extra": "mean: 44.92925000150194 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 17028.319798056535,
            "unit": "iter/sec",
            "range": "stddev: 0.000005802059661389783",
            "extra": "mean: 58.725700002071335 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 76007.20573632598,
            "unit": "iter/sec",
            "range": "stddev: 0.000003835007172080187",
            "extra": "mean: 13.156647324584805 usec\nrounds: 89856"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 49282.258678066144,
            "unit": "iter/sec",
            "range": "stddev: 0.000030186969466854914",
            "extra": "mean: 20.291277770616183 usec\nrounds: 61882"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 27405.447502811105,
            "unit": "iter/sec",
            "range": "stddev: 0.000030029172220007637",
            "extra": "mean: 36.48909582291716 usec\nrounds: 32894"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 19142.569908689347,
            "unit": "iter/sec",
            "range": "stddev: 0.000006436989780074432",
            "extra": "mean: 52.23958981317718 usec\nrounds: 22107"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 511.12349658991326,
            "unit": "iter/sec",
            "range": "stddev: 0.00007518105455527788",
            "extra": "mean: 1.9564743289474016 msec\nrounds: 532"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 49.80029939000481,
            "unit": "iter/sec",
            "range": "stddev: 0.0017366103209619026",
            "extra": "mean: 20.08020056603727 msec\nrounds: 53"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 453.12116460523816,
            "unit": "iter/sec",
            "range": "stddev: 0.000075652001487781",
            "extra": "mean: 2.2069152317597123 msec\nrounds: 466"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 139.43962325987937,
            "unit": "iter/sec",
            "range": "stddev: 0.00014154633675774183",
            "extra": "mean: 7.1715626923077584 msec\nrounds: 143"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 451.81073997509526,
            "unit": "iter/sec",
            "range": "stddev: 0.00004190596544912107",
            "extra": "mean: 2.213316133333002 msec\nrounds: 465"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 494.77200186875007,
            "unit": "iter/sec",
            "range": "stddev: 0.00008166773756056346",
            "extra": "mean: 2.021132958661783 msec\nrounds: 508"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 495.55254709411173,
            "unit": "iter/sec",
            "range": "stddev: 0.0000427437621090293",
            "extra": "mean: 2.01794947047278 msec\nrounds: 508"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 68020.88694671412,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037466399611998602",
            "extra": "mean: 14.701366666732458 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 46392.58955825897,
            "unit": "iter/sec",
            "range": "stddev: 0.000003711714877323395",
            "extra": "mean: 21.555166666094767 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 20842.031987287446,
            "unit": "iter/sec",
            "range": "stddev: 0.0000064706314736449195",
            "extra": "mean: 47.979966665915676 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 48393.419142320665,
            "unit": "iter/sec",
            "range": "stddev: 0.00000450524338355813",
            "extra": "mean: 20.6639666657793 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 32734.93865427245,
            "unit": "iter/sec",
            "range": "stddev: 0.000008689150413370428",
            "extra": "mean: 30.548400000422284 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 20070.769533859428,
            "unit": "iter/sec",
            "range": "stddev: 0.000006965106232080389",
            "extra": "mean: 49.823699998796656 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 51067.39364045609,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032283845911845668",
            "extra": "mean: 19.581966666256296 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 35824.87368782189,
            "unit": "iter/sec",
            "range": "stddev: 0.000005732933953515197",
            "extra": "mean: 27.913566666389517 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 23904.115810223633,
            "unit": "iter/sec",
            "range": "stddev: 0.000003640141264971641",
            "extra": "mean: 41.83380000076416 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 12350.17709970804,
            "unit": "iter/sec",
            "range": "stddev: 0.000006251762207163048",
            "extra": "mean: 80.97049879743345 usec\nrounds: 13721"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 51957.47177089151,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024952646830992845",
            "extra": "mean: 19.24650999974631 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 39486.307774736306,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030310550722740784",
            "extra": "mean: 25.325234400361154 usec\nrounds: 42581"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "35a1ec364c74a42aad1660222d42693df5261418",
          "message": "fix: let the mutation run start again (merges PR #257, addresses #256)\n\nfix: let the mutation run start again (addresses #256)\n\nmutmut wraps every function of the package, and it runs all selected tests\nbefore it checks a mutant. Eight tests assert exact call stacks, warning\nlocations or lists of names, so the wrappers broke them and the run stopped\nthere. They now allow for mutmut's wrapper module when it is loaded, and\nassert what they did before in a normal run.\n\nA new workflow starts a mutation run for one mutant on pull requests that\nchange the package, its tests or the files they read.\n\nAddresses #256\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T18:23:25Z",
          "tree_id": "945c05a556e302778f083c5dcf81a1d84eae027c",
          "url": "https://github.com/endavis/pydatatracker/commit/35a1ec364c74a42aad1660222d42693df5261418"
        },
        "date": 1798136725812,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 212.52915570693565,
            "unit": "iter/sec",
            "range": "stddev: 0.00006724415848998475",
            "extra": "mean: 4.70523677880195 msec\nrounds: 217"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 21.601648005436815,
            "unit": "iter/sec",
            "range": "stddev: 0.0004809614189813548",
            "extra": "mean: 46.29276431818141 msec\nrounds: 22"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 217.84486143932125,
            "unit": "iter/sec",
            "range": "stddev: 0.00014164491354873898",
            "extra": "mean: 4.590422713636242 msec\nrounds: 220"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 21.339838833641142,
            "unit": "iter/sec",
            "range": "stddev: 0.00041931534137275913",
            "extra": "mean: 46.860710045455086 msec\nrounds: 22"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 8945.828090669827,
            "unit": "iter/sec",
            "range": "stddev: 0.000013672862944730304",
            "extra": "mean: 111.78395000044361 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 8173.163173562887,
            "unit": "iter/sec",
            "range": "stddev: 0.000003329764117921159",
            "extra": "mean: 122.35164999943038 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 8972.73007875342,
            "unit": "iter/sec",
            "range": "stddev: 0.000018693850277898277",
            "extra": "mean: 111.44879999989143 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 8504.511430644834,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027510798886323424",
            "extra": "mean: 117.58465000077933 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 8834.425636400496,
            "unit": "iter/sec",
            "range": "stddev: 0.000007788258614892568",
            "extra": "mean: 113.19355000054543 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7549.389046801521,
            "unit": "iter/sec",
            "range": "stddev: 0.000012003073516280513",
            "extra": "mean: 132.46105000028763 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 6164.289408482371,
            "unit": "iter/sec",
            "range": "stddev: 0.000029144464676573662",
            "extra": "mean: 162.22469999931377 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7712.214103392492,
            "unit": "iter/sec",
            "range": "stddev: 0.000005213490642909479",
            "extra": "mean: 129.66445000017757 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 186.5028694026315,
            "unit": "iter/sec",
            "range": "stddev: 0.00003759400656722028",
            "extra": "mean: 5.361847799998998 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 19.126844258140405,
            "unit": "iter/sec",
            "range": "stddev: 0.000394446823907685",
            "extra": "mean: 52.28254000000021 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 27418.25589769771,
            "unit": "iter/sec",
            "range": "stddev: 0.0000073476778034964655",
            "extra": "mean: 36.47204999950304 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 27301.10801572063,
            "unit": "iter/sec",
            "range": "stddev: 0.000006239856580117338",
            "extra": "mean: 36.62854999966214 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 3821.931619543513,
            "unit": "iter/sec",
            "range": "stddev: 0.00001686553504545759",
            "extra": "mean: 261.64779999895416 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 550.7068570330138,
            "unit": "iter/sec",
            "range": "stddev: 0.0000361252741462072",
            "extra": "mean: 1.8158480999993287 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 172078.53665029278,
            "unit": "iter/sec",
            "range": "stddev: 4.364836879320784e-7",
            "extra": "mean: 5.811299999791686 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 137419.26617598246,
            "unit": "iter/sec",
            "range": "stddev: 5.105468691693665e-7",
            "extra": "mean: 7.277000000271983 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 176720.59592001815,
            "unit": "iter/sec",
            "range": "stddev: 5.293240257101019e-7",
            "extra": "mean: 5.65864999941823 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 137881.58729227257,
            "unit": "iter/sec",
            "range": "stddev: 7.702813151826115e-7",
            "extra": "mean: 7.252600000029474 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 5605.854035329153,
            "unit": "iter/sec",
            "range": "stddev: 0.00001164967485248745",
            "extra": "mean: 178.38495146284774 usec\nrounds: 6016"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 2616.5899836681865,
            "unit": "iter/sec",
            "range": "stddev: 0.000020607401263477758",
            "extra": "mean: 382.1768050178439 usec\nrounds: 2790"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 19007.63061316484,
            "unit": "iter/sec",
            "range": "stddev: 0.00000761949602204829",
            "extra": "mean: 52.61045000040099 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 14200.884289034217,
            "unit": "iter/sec",
            "range": "stddev: 0.000005047712991843235",
            "extra": "mean: 70.41815000015106 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 51409.88354677376,
            "unit": "iter/sec",
            "range": "stddev: 0.00002042668245883774",
            "extra": "mean: 19.451512647177648 usec\nrounds: 59025"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 35722.43277189319,
            "unit": "iter/sec",
            "range": "stddev: 0.0000063303095994655225",
            "extra": "mean: 27.99361416355751 usec\nrounds: 43026"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 22710.495690897045,
            "unit": "iter/sec",
            "range": "stddev: 0.000006332315530962061",
            "extra": "mean: 44.03250433678671 usec\nrounds: 25826"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 16352.9181655618,
            "unit": "iter/sec",
            "range": "stddev: 0.000006388651410067422",
            "extra": "mean: 61.15116518505767 usec\nrounds: 17998"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 406.211335658054,
            "unit": "iter/sec",
            "range": "stddev: 0.00016372676434895663",
            "extra": "mean: 2.4617727577198716 msec\nrounds: 421"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 41.790061907516154,
            "unit": "iter/sec",
            "range": "stddev: 0.00035287326190384363",
            "extra": "mean: 23.929134209302163 msec\nrounds: 43"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 342.70305581983706,
            "unit": "iter/sec",
            "range": "stddev: 0.00005678559985571562",
            "extra": "mean: 2.9179780659023695 msec\nrounds: 349"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 118.07169942079071,
            "unit": "iter/sec",
            "range": "stddev: 0.00018392606959740453",
            "extra": "mean: 8.46943005737677 msec\nrounds: 122"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 337.7719829909416,
            "unit": "iter/sec",
            "range": "stddev: 0.00005566793837309575",
            "extra": "mean: 2.960577106322102 msec\nrounds: 348"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 381.4334316014604,
            "unit": "iter/sec",
            "range": "stddev: 0.00013223633002330928",
            "extra": "mean: 2.6216894408061404 msec\nrounds: 397"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 373.34860139538296,
            "unit": "iter/sec",
            "range": "stddev: 0.00012897436984401415",
            "extra": "mean: 2.6784618886009484 msec\nrounds: 386"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 58515.23443839003,
            "unit": "iter/sec",
            "range": "stddev: 6.050845297727802e-7",
            "extra": "mean: 17.089566667512678 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 44717.98602041268,
            "unit": "iter/sec",
            "range": "stddev: 0.000001275185543992547",
            "extra": "mean: 22.36236666703917 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 30566.45759411645,
            "unit": "iter/sec",
            "range": "stddev: 0.0000055731093499000614",
            "extra": "mean: 32.71559999783828 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 37051.21713197087,
            "unit": "iter/sec",
            "range": "stddev: 0.000004809296173234403",
            "extra": "mean: 26.98966666703958 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 29065.76808350831,
            "unit": "iter/sec",
            "range": "stddev: 0.000006738969673628323",
            "extra": "mean: 34.4047333319016 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 25357.712802156504,
            "unit": "iter/sec",
            "range": "stddev: 0.000005126471631769185",
            "extra": "mean: 39.43573333297461 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 40155.105789669025,
            "unit": "iter/sec",
            "range": "stddev: 0.000003076662203539797",
            "extra": "mean: 24.903433332686593 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 30159.301430549425,
            "unit": "iter/sec",
            "range": "stddev: 0.000005462837136782613",
            "extra": "mean: 33.15726666623201 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 27449.07510210342,
            "unit": "iter/sec",
            "range": "stddev: 0.0000037361345898897726",
            "extra": "mean: 36.43110000173995 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 9505.787419443934,
            "unit": "iter/sec",
            "range": "stddev: 0.000007143764234572046",
            "extra": "mean: 105.19907040573159 usec\nrounds: 10056"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 42372.35170083181,
            "unit": "iter/sec",
            "range": "stddev: 0.000003525880926456519",
            "extra": "mean: 23.60029500039218 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 33281.098767873584,
            "unit": "iter/sec",
            "range": "stddev: 0.0000027163223410968538",
            "extra": "mean: 30.047084892681045 usec\nrounds: 34950"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1637968c5d8ffcad158aaee5e5d95356fce74f25",
          "message": "fix: limit the memory of a mutation run (merges PR #259, addresses #258)\n\nfix: limit the memory of a mutation run (addresses #258)\n\nmutmut limits the time of a mutant, not its memory, and a mutant that\nallocates without end used all the memory of the machine. tests/conftest.py\nnow lowers the address-space limit when mutmut is loaded, and\nevery process of the run inherits it. A normal test run is not limited.\n\nAddresses #258\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T19:28:06Z",
          "tree_id": "05bed1d982dce96ad0a6356d38dbc9d0582016e6",
          "url": "https://github.com/endavis/pydatatracker/commit/1637968c5d8ffcad158aaee5e5d95356fce74f25"
        },
        "date": 1798140596281,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 448.3090989145178,
            "unit": "iter/sec",
            "range": "stddev: 0.00005417745450636554",
            "extra": "mean: 2.2306038454746533 msec\nrounds: 453"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 43.097817405659406,
            "unit": "iter/sec",
            "range": "stddev: 0.00020907018075007843",
            "extra": "mean: 23.20303115555649 msec\nrounds: 45"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 438.6813561053726,
            "unit": "iter/sec",
            "range": "stddev: 0.000029595439747533347",
            "extra": "mean: 2.2795589237665186 msec\nrounds: 446"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 43.46900423961037,
            "unit": "iter/sec",
            "range": "stddev: 0.00038598070850954353",
            "extra": "mean: 23.004897799999924 msec\nrounds: 45"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 14878.616526768366,
            "unit": "iter/sec",
            "range": "stddev: 0.000011458552551429568",
            "extra": "mean: 67.21054999978548 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 9438.98451633508,
            "unit": "iter/sec",
            "range": "stddev: 0.000010624182893270687",
            "extra": "mean: 105.94359999949177 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 15860.491120074184,
            "unit": "iter/sec",
            "range": "stddev: 0.000005493558552630328",
            "extra": "mean: 63.04975000013258 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 9935.365479858328,
            "unit": "iter/sec",
            "range": "stddev: 0.000009489334392186914",
            "extra": "mean: 100.65055000012535 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 14097.234263432905,
            "unit": "iter/sec",
            "range": "stddev: 0.000010946252904056504",
            "extra": "mean: 70.93590000089023 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 9575.664024376558,
            "unit": "iter/sec",
            "range": "stddev: 0.000008559967993239613",
            "extra": "mean: 104.43140000049311 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 13998.779306535242,
            "unit": "iter/sec",
            "range": "stddev: 0.00001796547021465248",
            "extra": "mean: 71.43479999953684 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 9480.083765937094,
            "unit": "iter/sec",
            "range": "stddev: 0.000010833816255450556",
            "extra": "mean: 105.48430000092424 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 356.70080293342727,
            "unit": "iter/sec",
            "range": "stddev: 0.00007053147941757219",
            "extra": "mean: 2.8034700000006296 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 35.86704345234776,
            "unit": "iter/sec",
            "range": "stddev: 0.00043536176722558216",
            "extra": "mean: 27.880748000001176 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 42883.209720274965,
            "unit": "iter/sec",
            "range": "stddev: 0.000006843480188628992",
            "extra": "mean: 23.319150001199773 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 44337.24683378156,
            "unit": "iter/sec",
            "range": "stddev: 0.000005670169285276746",
            "extra": "mean: 22.5544000002742 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5353.018165457575,
            "unit": "iter/sec",
            "range": "stddev: 0.00000937486048497191",
            "extra": "mean: 186.81050000033395 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 735.3442940809616,
            "unit": "iter/sec",
            "range": "stddev: 0.00004709408664235611",
            "extra": "mean: 1.3599072000005208 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 227904.64469869176,
            "unit": "iter/sec",
            "range": "stddev: 5.418306787860407e-7",
            "extra": "mean: 4.387799999960862 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 116362.9593310461,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010959291944647017",
            "extra": "mean: 8.593800000866736 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 243474.87333957353,
            "unit": "iter/sec",
            "range": "stddev: 4.446548755520596e-7",
            "extra": "mean: 4.107200000902367 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 130744.5904286906,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013735490906360237",
            "extra": "mean: 7.648500000811964 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 11973.736572866592,
            "unit": "iter/sec",
            "range": "stddev: 0.000004689216327490393",
            "extra": "mean: 83.5161182905992 usec\nrounds: 12706"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 5535.418294692242,
            "unit": "iter/sec",
            "range": "stddev: 0.000008712328882969258",
            "extra": "mean: 180.65482078542686 usec\nrounds: 5831"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 32007.63061779839,
            "unit": "iter/sec",
            "range": "stddev: 0.000013546911131001915",
            "extra": "mean: 31.242550001309155 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 24127.780727038673,
            "unit": "iter/sec",
            "range": "stddev: 0.000003539063909171312",
            "extra": "mean: 41.44599999946763 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 85407.64821409478,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029088648579634743",
            "extra": "mean: 11.70855328428269 usec\nrounds: 94465"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 65535.06709449316,
            "unit": "iter/sec",
            "range": "stddev: 0.000020985556909009",
            "extra": "mean: 15.25900627458164 usec\nrounds: 72993"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 36663.90426548651,
            "unit": "iter/sec",
            "range": "stddev: 0.00002096993399075071",
            "extra": "mean: 27.274782106098503 usec\nrounds: 41176"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 24491.957771658996,
            "unit": "iter/sec",
            "range": "stddev: 0.00000468735939417686",
            "extra": "mean: 40.82972906139645 usec\nrounds: 26733"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 554.1086157632174,
            "unit": "iter/sec",
            "range": "stddev: 0.00004046475344649394",
            "extra": "mean: 1.804700326889199 msec\nrounds: 569"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 52.99525623081008,
            "unit": "iter/sec",
            "range": "stddev: 0.0016998436812117115",
            "extra": "mean: 18.869613454545878 msec\nrounds: 55"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 496.45419852878837,
            "unit": "iter/sec",
            "range": "stddev: 0.00004943183175272632",
            "extra": "mean: 2.0142845059291243 msec\nrounds: 506"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 166.73363264633474,
            "unit": "iter/sec",
            "range": "stddev: 0.00024362376370472974",
            "extra": "mean: 5.997590192982476 msec\nrounds: 171"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 498.8601158620641,
            "unit": "iter/sec",
            "range": "stddev: 0.000026155221642930625",
            "extra": "mean: 2.0045699549901523 msec\nrounds: 511"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 547.6445390746736,
            "unit": "iter/sec",
            "range": "stddev: 0.00003120465106088565",
            "extra": "mean: 1.8260019568343508 msec\nrounds: 556"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 541.5412010840672,
            "unit": "iter/sec",
            "range": "stddev: 0.000038164506183824445",
            "extra": "mean: 1.846581567567124 msec\nrounds: 555"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 103471.82460393237,
            "unit": "iter/sec",
            "range": "stddev: 5.087654253898068e-7",
            "extra": "mean: 9.664466668368732 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 68748.99740778397,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018087803543437036",
            "extra": "mean: 14.545666667231671 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 31741.228576141155,
            "unit": "iter/sec",
            "range": "stddev: 0.00000746223121751307",
            "extra": "mean: 31.504766666519878 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 65773.03042220011,
            "unit": "iter/sec",
            "range": "stddev: 0.000004178332848175542",
            "extra": "mean: 15.203800001017953 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 35985.24604685887,
            "unit": "iter/sec",
            "range": "stddev: 0.0000031172656553473867",
            "extra": "mean: 27.78916666841269 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 28570.25855114125,
            "unit": "iter/sec",
            "range": "stddev: 0.0000035469751143349526",
            "extra": "mean: 35.00143333354799 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 58431.69334998204,
            "unit": "iter/sec",
            "range": "stddev: 0.000007868846219685634",
            "extra": "mean: 17.114000000143882 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 39409.33291788999,
            "unit": "iter/sec",
            "range": "stddev: 0.0000039335198510306954",
            "extra": "mean: 25.37470000021358 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 29973.323742287695,
            "unit": "iter/sec",
            "range": "stddev: 0.000003227714916818355",
            "extra": "mean: 33.36299999953477 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17138.26504182478,
            "unit": "iter/sec",
            "range": "stddev: 0.0000036902473092812724",
            "extra": "mean: 58.34896341955078 usec\nrounds: 17605"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 82428.64461380766,
            "unit": "iter/sec",
            "range": "stddev: 0.000001900267600394539",
            "extra": "mean: 12.131704999944759 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 46148.33830682397,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013903935951747404",
            "extra": "mean: 21.66925260344921 usec\nrounds: 47822"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "da5de6f1f9e80824ecf792f22271d69abd7152dc",
          "message": "fix: report a stored child where it is held (merges PR #263, addresses #262)\n\nfix: report a stored child where it is held (addresses #262)\n\nA child attached with tracking_parent kept its tracking_location after it was\nstored, so a TrackedDict or TrackedAttr forwarded its changes with the wrong\npath. The first store now sets the location, a failed call puts the old one\nback, and an attachment that had to wait no longer replaces the location of a\nchild stored meanwhile.\n\nAddresses #262\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T20:24:33Z",
          "tree_id": "b918cd5cc00cf0a4c72a5f35d5d03638f5032436",
          "url": "https://github.com/endavis/pydatatracker/commit/da5de6f1f9e80824ecf792f22271d69abd7152dc"
        },
        "date": 1798144001929,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 370.2571840413734,
            "unit": "iter/sec",
            "range": "stddev: 0.00003612048370984641",
            "extra": "mean: 2.7008253805772413 msec\nrounds: 381"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 36.77495430356242,
            "unit": "iter/sec",
            "range": "stddev: 0.0004971700071053315",
            "extra": "mean: 27.192419921052878 msec\nrounds: 38"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 366.5841643980751,
            "unit": "iter/sec",
            "range": "stddev: 0.00002690144213595534",
            "extra": "mean: 2.727886518617036 msec\nrounds: 376"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 36.364645281509866,
            "unit": "iter/sec",
            "range": "stddev: 0.00008851103588219022",
            "extra": "mean: 27.499237027027032 msec\nrounds: 37"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 12972.70931132784,
            "unit": "iter/sec",
            "range": "stddev: 0.000011501524519214678",
            "extra": "mean: 77.0849000005569 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 8129.033779072437,
            "unit": "iter/sec",
            "range": "stddev: 0.000011108636720015772",
            "extra": "mean: 123.01584999860893 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 14255.065894143798,
            "unit": "iter/sec",
            "range": "stddev: 0.000004490569387325072",
            "extra": "mean: 70.15049999949952 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 8028.356154030558,
            "unit": "iter/sec",
            "range": "stddev: 0.000012014214664289818",
            "extra": "mean: 124.55849999852829 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 12854.80879101612,
            "unit": "iter/sec",
            "range": "stddev: 0.000005765546160141956",
            "extra": "mean: 77.79190000078984 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7694.441420159311,
            "unit": "iter/sec",
            "range": "stddev: 0.000015302482112404208",
            "extra": "mean: 129.9639499990235 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 12562.806179207479,
            "unit": "iter/sec",
            "range": "stddev: 0.00001756010463376037",
            "extra": "mean: 79.60004999958414 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7782.225319551566,
            "unit": "iter/sec",
            "range": "stddev: 0.000011162718451143571",
            "extra": "mean: 128.49794999993946 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 313.40448534511694,
            "unit": "iter/sec",
            "range": "stddev: 0.00005187357031993703",
            "extra": "mean: 3.1907647999958044 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 31.792363413271016,
            "unit": "iter/sec",
            "range": "stddev: 0.00014938984521321245",
            "extra": "mean: 31.454094399995824 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 48597.949169693085,
            "unit": "iter/sec",
            "range": "stddev: 0.00000822631774595026",
            "extra": "mean: 20.576999998667134 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 46841.69848238343,
            "unit": "iter/sec",
            "range": "stddev: 0.000006898716763508037",
            "extra": "mean: 21.348499998907755 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5872.468195445978,
            "unit": "iter/sec",
            "range": "stddev: 0.000006282929188156049",
            "extra": "mean: 170.28615000000968 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 801.4331227096365,
            "unit": "iter/sec",
            "range": "stddev: 0.000020637398116811466",
            "extra": "mean: 1.2477647500006128 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 203237.57460068635,
            "unit": "iter/sec",
            "range": "stddev: 0.00000207658036907168",
            "extra": "mean: 4.920349999082418 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 92053.48308426383,
            "unit": "iter/sec",
            "range": "stddev: 0.0000016819313129006023",
            "extra": "mean: 10.863249998749325 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 231972.81285385185,
            "unit": "iter/sec",
            "range": "stddev: 5.936806051008982e-7",
            "extra": "mean: 4.310849998745425 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 97174.64712735593,
            "unit": "iter/sec",
            "range": "stddev: 0.000005155687263779623",
            "extra": "mean: 10.290750000763182 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 9403.60792641599,
            "unit": "iter/sec",
            "range": "stddev: 0.000005673083240897512",
            "extra": "mean: 106.34216226634315 usec\nrounds: 10113"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4475.440545634909,
            "unit": "iter/sec",
            "range": "stddev: 0.000008852543521874752",
            "extra": "mean: 223.4416902209423 usec\nrounds: 4755"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 29196.313089034928,
            "unit": "iter/sec",
            "range": "stddev: 0.000011382040885212144",
            "extra": "mean: 34.250900000643014 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23418.27140411484,
            "unit": "iter/sec",
            "range": "stddev: 0.0000047258962087470455",
            "extra": "mean: 42.701699999270204 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 101799.75528594111,
            "unit": "iter/sec",
            "range": "stddev: 0.000024189843685051277",
            "extra": "mean: 9.823206324918381 usec\nrounds: 121551"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 66422.92491785818,
            "unit": "iter/sec",
            "range": "stddev: 0.00001999996294675602",
            "extra": "mean: 15.055043138143173 usec\nrounds: 84890"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 36632.591230249505,
            "unit": "iter/sec",
            "range": "stddev: 0.000003371032894934634",
            "extra": "mean: 27.298096214778443 usec\nrounds: 44172"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 25042.81329129546,
            "unit": "iter/sec",
            "range": "stddev: 0.000033728494028150785",
            "extra": "mean: 39.931615843958966 usec\nrounds: 29803"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 676.4217570087229,
            "unit": "iter/sec",
            "range": "stddev: 0.000034400725861826655",
            "extra": "mean: 1.4783675859602847 msec\nrounds: 698"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 63.46453563526027,
            "unit": "iter/sec",
            "range": "stddev: 0.0009785034373154605",
            "extra": "mean: 15.756831590908387 msec\nrounds: 66"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 601.6282589467709,
            "unit": "iter/sec",
            "range": "stddev: 0.00003506480620823192",
            "extra": "mean: 1.6621559661287038 msec\nrounds: 620"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 192.84841546133725,
            "unit": "iter/sec",
            "range": "stddev: 0.00007763001015287606",
            "extra": "mean: 5.185419841836774 msec\nrounds: 196"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 609.6458018758844,
            "unit": "iter/sec",
            "range": "stddev: 0.000026165611473978474",
            "extra": "mean: 1.6402967049440724 msec\nrounds: 627"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 660.80008608616,
            "unit": "iter/sec",
            "range": "stddev: 0.000022284432272852508",
            "extra": "mean: 1.5133169941349138 msec\nrounds: 682"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 652.8460101262901,
            "unit": "iter/sec",
            "range": "stddev: 0.000020496273042295823",
            "extra": "mean: 1.531754785185184 msec\nrounds: 675"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 95759.7579061065,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015702223075124038",
            "extra": "mean: 10.442800001442265 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 60438.176781992326,
            "unit": "iter/sec",
            "range": "stddev: 0.000005871899291931065",
            "extra": "mean: 16.545833333244293 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 23160.47895839232,
            "unit": "iter/sec",
            "range": "stddev: 0.000007343249708399746",
            "extra": "mean: 43.177000000582666 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 63054.35285752416,
            "unit": "iter/sec",
            "range": "stddev: 0.000003857327693000587",
            "extra": "mean: 15.859333331983786 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 45290.67555703271,
            "unit": "iter/sec",
            "range": "stddev: 0.0000018742578043004058",
            "extra": "mean: 22.07959999935838 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 25743.559818823644,
            "unit": "iter/sec",
            "range": "stddev: 0.00000494867324896141",
            "extra": "mean: 38.84466666761455 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 69901.55531064476,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028506800646906764",
            "extra": "mean: 14.30583333312067 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 24112.22795336243,
            "unit": "iter/sec",
            "range": "stddev: 0.0000043328553775073506",
            "extra": "mean: 41.4727333340655 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 12733.895124474058,
            "unit": "iter/sec",
            "range": "stddev: 0.000011534340036412715",
            "extra": "mean: 78.53056666675684 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 16884.398778476287,
            "unit": "iter/sec",
            "range": "stddev: 0.0000048706968406832144",
            "extra": "mean: 59.226272319199744 usec\nrounds: 18941"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 71932.30306491304,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010965449527843229",
            "extra": "mean: 13.901960001163616 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 55962.220323928086,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019235978927752673",
            "extra": "mean: 17.869198080627694 usec\nrounds: 60021"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fa643e4f35a0b359e7fd93b30587bb1d1d5b15ff",
          "message": "fix: report a value linked late where it is held (merges PR #265, addresses #264)\n\nfix: report a value linked late where it is held (addresses #264)\n\nA value that would close a cycle waits unlinked. Only the place of its last store\nwas remembered, so when that place was emptied before the cycle broke, the value\nwas linked at a key or attribute that no longer held it. Look the place up when\nsuch a value is linked.\n\nAddresses #264\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T21:09:55Z",
          "tree_id": "bb6c8796ff11df108547d9d523c444656e7f684c",
          "url": "https://github.com/endavis/pydatatracker/commit/fa643e4f35a0b359e7fd93b30587bb1d1d5b15ff"
        },
        "date": 1798146710094,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 212.0915725831186,
            "unit": "iter/sec",
            "range": "stddev: 0.00009794039665722254",
            "extra": "mean: 4.71494452995345 msec\nrounds: 217"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 21.05245808251762,
            "unit": "iter/sec",
            "range": "stddev: 0.0006979863672841631",
            "extra": "mean: 47.50039145454563 msec\nrounds: 22"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 210.70257986819894,
            "unit": "iter/sec",
            "range": "stddev: 0.00011772179525223207",
            "extra": "mean: 4.746026368663978 msec\nrounds: 217"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 20.458332695599648,
            "unit": "iter/sec",
            "range": "stddev: 0.0014153115783105605",
            "extra": "mean: 48.87983859090768 msec\nrounds: 22"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 8032.425294608213,
            "unit": "iter/sec",
            "range": "stddev: 0.000026081700726460194",
            "extra": "mean: 124.49539999721539 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 6472.054155694728,
            "unit": "iter/sec",
            "range": "stddev: 0.000008300180616916758",
            "extra": "mean: 154.51044999679198 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 8692.054419326201,
            "unit": "iter/sec",
            "range": "stddev: 0.000022405809542414715",
            "extra": "mean: 115.04759999851899 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 6726.754522549768,
            "unit": "iter/sec",
            "range": "stddev: 0.00002848341224282869",
            "extra": "mean: 148.6601000003418 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 8738.512679011095,
            "unit": "iter/sec",
            "range": "stddev: 0.000012805177669341921",
            "extra": "mean: 114.43594999889228 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 6718.028231826869,
            "unit": "iter/sec",
            "range": "stddev: 0.000014830304184650696",
            "extra": "mean: 148.85320000033175 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 8681.923410526359,
            "unit": "iter/sec",
            "range": "stddev: 0.000020996892455016084",
            "extra": "mean: 115.18185000198855 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 6698.430624699161,
            "unit": "iter/sec",
            "range": "stddev: 0.00001434677210757766",
            "extra": "mean: 149.28869999977223 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 184.33291172720297,
            "unit": "iter/sec",
            "range": "stddev: 0.00005137168124263512",
            "extra": "mean: 5.4249671999969 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 17.89139740713015,
            "unit": "iter/sec",
            "range": "stddev: 0.0003586881917981277",
            "extra": "mean: 55.89278339999737 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 26304.575418407774,
            "unit": "iter/sec",
            "range": "stddev: 0.000008311421579055903",
            "extra": "mean: 38.01619999919126 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 25107.99576697819,
            "unit": "iter/sec",
            "range": "stddev: 0.000008573132440806613",
            "extra": "mean: 39.827949999704515 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 3710.2805194505363,
            "unit": "iter/sec",
            "range": "stddev: 0.00005277122029184392",
            "extra": "mean: 269.52140000133795 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 544.562458087488,
            "unit": "iter/sec",
            "range": "stddev: 0.000044249861350869234",
            "extra": "mean: 1.836336649999737 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 167609.4698751628,
            "unit": "iter/sec",
            "range": "stddev: 8.221695858513588e-7",
            "extra": "mean: 5.966250002131801 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 95039.41760488896,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029052409919085236",
            "extra": "mean: 10.521949999287017 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 181968.71961999312,
            "unit": "iter/sec",
            "range": "stddev: 4.972024345664801e-7",
            "extra": "mean: 5.495449998704771 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 119376.61527729266,
            "unit": "iter/sec",
            "range": "stddev: 5.875961956101013e-7",
            "extra": "mean: 8.376850002633773 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 5208.1815622048025,
            "unit": "iter/sec",
            "range": "stddev: 0.000033070155314154556",
            "extra": "mean: 192.00559505392235 usec\nrounds: 5944"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 2650.653631814,
            "unit": "iter/sec",
            "range": "stddev: 0.00003134421961712532",
            "extra": "mean: 377.26543672008944 usec\nrounds: 2805"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 18798.635594984815,
            "unit": "iter/sec",
            "range": "stddev: 0.000013499245652669944",
            "extra": "mean: 53.19535000012365 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 14388.716943806889,
            "unit": "iter/sec",
            "range": "stddev: 0.000006138446459982563",
            "extra": "mean: 69.49889999958714 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 49734.550211199574,
            "unit": "iter/sec",
            "range": "stddev: 0.00002028894077358475",
            "extra": "mean: 20.106746632943572 usec\nrounds: 58062"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 36537.92897375348,
            "unit": "iter/sec",
            "range": "stddev: 0.0000166623223242754",
            "extra": "mean: 27.36881996563999 usec\nrounds: 41331"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 21692.107100354537,
            "unit": "iter/sec",
            "range": "stddev: 0.000006845219401466799",
            "extra": "mean: 46.099717070991964 usec\nrounds: 24978"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 15788.868673931805,
            "unit": "iter/sec",
            "range": "stddev: 0.000007587975590197818",
            "extra": "mean: 63.33576018977528 usec\nrounds: 17272"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 404.1625125560619,
            "unit": "iter/sec",
            "range": "stddev: 0.00014973478696775886",
            "extra": "mean: 2.4742522350122433 msec\nrounds: 417"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 40.53382485516825,
            "unit": "iter/sec",
            "range": "stddev: 0.0012601237527114886",
            "extra": "mean: 24.67075346511484 msec\nrounds: 43"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 333.4834155640614,
            "unit": "iter/sec",
            "range": "stddev: 0.0000818028408363038",
            "extra": "mean: 2.998649867815997 msec\nrounds: 348"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 117.83061784608766,
            "unit": "iter/sec",
            "range": "stddev: 0.00046080350420912484",
            "extra": "mean: 8.486758520660707 msec\nrounds: 121"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 333.16992612643435,
            "unit": "iter/sec",
            "range": "stddev: 0.00009547374463590068",
            "extra": "mean: 3.0014713861674025 msec\nrounds: 347"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 381.0545103599059,
            "unit": "iter/sec",
            "range": "stddev: 0.000055225630592064576",
            "extra": "mean: 2.6242964531649298 msec\nrounds: 395"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 379.70740983477197,
            "unit": "iter/sec",
            "range": "stddev: 0.00009955561094943872",
            "extra": "mean: 2.6336067564105363 msec\nrounds: 390"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 56548.505428524375,
            "unit": "iter/sec",
            "range": "stddev: 0.0000026901406034178544",
            "extra": "mean: 17.683933331606266 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 43572.54174390548,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022865136956919013",
            "extra": "mean: 22.95023333450293 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 26118.88970470385,
            "unit": "iter/sec",
            "range": "stddev: 0.0000075426645014895415",
            "extra": "mean: 38.28646666477198 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 36560.308662644784,
            "unit": "iter/sec",
            "range": "stddev: 0.0000054145218042707425",
            "extra": "mean: 27.352066669550368 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 26853.591533673687,
            "unit": "iter/sec",
            "range": "stddev: 0.000006139793253430712",
            "extra": "mean: 37.23896666656401 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 21723.089978650685,
            "unit": "iter/sec",
            "range": "stddev: 0.000012141395387654327",
            "extra": "mean: 46.03396666785405 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 39775.981673217015,
            "unit": "iter/sec",
            "range": "stddev: 0.000004123694145447198",
            "extra": "mean: 25.140799998742597 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 31191.386184511222,
            "unit": "iter/sec",
            "range": "stddev: 0.000003977793918848725",
            "extra": "mean: 32.060133335676255 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 24430.803009310355,
            "unit": "iter/sec",
            "range": "stddev: 0.000007942883001384001",
            "extra": "mean: 40.931933331004686 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 9532.62909078948,
            "unit": "iter/sec",
            "range": "stddev: 0.000007787828517242934",
            "extra": "mean: 104.90285423632079 usec\nrounds: 10174"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 42370.45762027818,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024895333773008215",
            "extra": "mean: 23.60135000103014 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 32814.91233262715,
            "unit": "iter/sec",
            "range": "stddev: 0.000003356727088746032",
            "extra": "mean: 30.473950070734208 usec\nrounds: 34669"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0aa1713d5539637d1e5e330cdc042a50c7e81d8c",
          "message": "chore: catch or accept every surviving mutant (merges PR #266, addresses #261)\n\nchore: catch or accept every surviving mutant (addresses #261)\n\nAdd behavior tests for the surviving mutants that change something a caller can\nsee, and record the rest in .config/mutation-accepted.toml, each with the reason\nno input tells it from the original. Entries that matched nothing any more are\nremoved.\n\nBranches and parameters no input could reach are removed from the private\nmodules. _WARNING_SKIPS is a list so that a test can add mutmut's wrapper to it\nand check where a deprecation warning points.\n\nAddresses #261\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T21:43:03Z",
          "tree_id": "5f419e8a308547d811e36b607f01234beb6cb2d8",
          "url": "https://github.com/endavis/pydatatracker/commit/0aa1713d5539637d1e5e330cdc042a50c7e81d8c"
        },
        "date": 1798148693029,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 315.0346494691465,
            "unit": "iter/sec",
            "range": "stddev: 0.00013396066670789803",
            "extra": "mean: 3.1742540120112626 msec\nrounds: 333"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 30.600792423655296,
            "unit": "iter/sec",
            "range": "stddev: 0.0009977298929464953",
            "extra": "mean: 32.67889230302975 msec\nrounds: 33"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 302.43747457126193,
            "unit": "iter/sec",
            "range": "stddev: 0.00020372476135689912",
            "extra": "mean: 3.3064685565755663 msec\nrounds: 327"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 29.994563372907287,
            "unit": "iter/sec",
            "range": "stddev: 0.0006870899210934189",
            "extra": "mean: 33.33937512500196 msec\nrounds: 32"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 10762.484347522708,
            "unit": "iter/sec",
            "range": "stddev: 0.000016342887132959744",
            "extra": "mean: 92.91534999817941 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 7354.980020202007,
            "unit": "iter/sec",
            "range": "stddev: 0.000013562733473929086",
            "extra": "mean: 135.96229999990328 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 11820.65233435843,
            "unit": "iter/sec",
            "range": "stddev: 0.000008270206204835696",
            "extra": "mean: 84.59770000115441 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 7404.519644797063,
            "unit": "iter/sec",
            "range": "stddev: 0.000013833401325982762",
            "extra": "mean: 135.05264999906785 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 11300.09898914576,
            "unit": "iter/sec",
            "range": "stddev: 0.000008164757351344688",
            "extra": "mean: 88.49479999781806 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 7492.407381700983,
            "unit": "iter/sec",
            "range": "stddev: 0.00001202044847137241",
            "extra": "mean: 133.46844999944096 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 11043.738173159507,
            "unit": "iter/sec",
            "range": "stddev: 0.00001577113671905927",
            "extra": "mean: 90.54904999743485 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7010.528411664077,
            "unit": "iter/sec",
            "range": "stddev: 0.000011654255342447296",
            "extra": "mean: 142.64259999805518 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 250.88057828517307,
            "unit": "iter/sec",
            "range": "stddev: 0.00007666560262131534",
            "extra": "mean: 3.985960200009231 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 27.47823539652089,
            "unit": "iter/sec",
            "range": "stddev: 0.0009287004435926158",
            "extra": "mean: 36.392438800004356 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 45384.19993834007,
            "unit": "iter/sec",
            "range": "stddev: 0.000008218721338176836",
            "extra": "mean: 22.03410000305439 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 40721.75233365055,
            "unit": "iter/sec",
            "range": "stddev: 0.000007849719651435566",
            "extra": "mean: 24.556900002892235 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 4975.218436994526,
            "unit": "iter/sec",
            "range": "stddev: 0.000006044264918243851",
            "extra": "mean: 200.99619999882634 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 658.0372755093196,
            "unit": "iter/sec",
            "range": "stddev: 0.0001668047353106986",
            "extra": "mean: 1.5196707499981699 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 177752.49742021,
            "unit": "iter/sec",
            "range": "stddev: 9.914434238560528e-7",
            "extra": "mean: 5.625800000075287 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 82129.45245567203,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029523343974450085",
            "extra": "mean: 12.175899998112527 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 189794.7370740961,
            "unit": "iter/sec",
            "range": "stddev: 7.108882700462226e-7",
            "extra": "mean: 5.2688499977193715 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 85112.17785989934,
            "unit": "iter/sec",
            "range": "stddev: 0.000004645842415250806",
            "extra": "mean: 11.749199998689619 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 7654.990401033318,
            "unit": "iter/sec",
            "range": "stddev: 0.00001299686108054642",
            "extra": "mean: 130.6337366360399 usec\nrounds: 8680"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 3668.2020444107125,
            "unit": "iter/sec",
            "range": "stddev: 0.00002065467986106282",
            "extra": "mean: 272.61311887760195 usec\nrounds: 4063"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 25066.83444859545,
            "unit": "iter/sec",
            "range": "stddev: 0.00000986839337238751",
            "extra": "mean: 39.89334999801031 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 20039.176591031886,
            "unit": "iter/sec",
            "range": "stddev: 0.0000034717975124104046",
            "extra": "mean: 49.90224999801285 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 87432.93244122945,
            "unit": "iter/sec",
            "range": "stddev: 0.0000024240188678622104",
            "extra": "mean: 11.437337992434127 usec\nrounds: 105742"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 57510.75325988038,
            "unit": "iter/sec",
            "range": "stddev: 0.000024255205266774736",
            "extra": "mean: 17.3880525522103 usec\nrounds: 75563"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 31375.143730991036,
            "unit": "iter/sec",
            "range": "stddev: 0.000024813684468833392",
            "extra": "mean: 31.87236395071053 usec\nrounds: 40184"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 21546.112703378087,
            "unit": "iter/sec",
            "range": "stddev: 0.000007301643582429332",
            "extra": "mean: 46.41208434054167 usec\nrounds: 26393"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 575.5017683334379,
            "unit": "iter/sec",
            "range": "stddev: 0.000078619856273775",
            "extra": "mean: 1.7376141221873944 msec\nrounds: 622"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 55.602233106686924,
            "unit": "iter/sec",
            "range": "stddev: 0.001491306616543921",
            "extra": "mean: 17.984889169491584 msec\nrounds: 59"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 522.9651093478224,
            "unit": "iter/sec",
            "range": "stddev: 0.00010211005615725342",
            "extra": "mean: 1.912173455026621 msec\nrounds: 567"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 157.15914639938038,
            "unit": "iter/sec",
            "range": "stddev: 0.00021912651986560002",
            "extra": "mean: 6.362976784429409 msec\nrounds: 167"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 525.1292942342952,
            "unit": "iter/sec",
            "range": "stddev: 0.00008601196218064103",
            "extra": "mean: 1.904292925532037 msec\nrounds: 564"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 574.9043759927443,
            "unit": "iter/sec",
            "range": "stddev: 0.00008522491315480571",
            "extra": "mean: 1.7394197048390891 msec\nrounds: 620"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 563.8025072677831,
            "unit": "iter/sec",
            "range": "stddev: 0.00008543260543205778",
            "extra": "mean: 1.7736707217675443 msec\nrounds: 611"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 84606.90222857572,
            "unit": "iter/sec",
            "range": "stddev: 0.0000023761441899489065",
            "extra": "mean: 11.81936666701707 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 54751.819133500205,
            "unit": "iter/sec",
            "range": "stddev: 0.0000022172315725316532",
            "extra": "mean: 18.264233331895717 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 22709.65554056881,
            "unit": "iter/sec",
            "range": "stddev: 0.000007014106856462251",
            "extra": "mean: 44.034133332123325 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 56827.76074850123,
            "unit": "iter/sec",
            "range": "stddev: 0.000003531665518280374",
            "extra": "mean: 17.597033330692586 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 33776.10048061476,
            "unit": "iter/sec",
            "range": "stddev: 0.000003988397611158056",
            "extra": "mean: 29.60673333423832 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 20966.895368796762,
            "unit": "iter/sec",
            "range": "stddev: 0.00000800822909245512",
            "extra": "mean: 47.69423333357281 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 58249.260231717264,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032268133279314393",
            "extra": "mean: 17.167600000789207 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 33442.579093826775,
            "unit": "iter/sec",
            "range": "stddev: 0.000013405406608645841",
            "extra": "mean: 29.90199999809799 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 24069.28101917756,
            "unit": "iter/sec",
            "range": "stddev: 0.000004757082142097244",
            "extra": "mean: 41.546733332135474 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 14389.865318967144,
            "unit": "iter/sec",
            "range": "stddev: 0.000007143497644924035",
            "extra": "mean: 69.49335367871092 usec\nrounds: 16351"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 58974.973672733584,
            "unit": "iter/sec",
            "range": "stddev: 0.0000020329077641155923",
            "extra": "mean: 16.956345000664896 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 46424.66320744862,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028075129171004263",
            "extra": "mean: 21.54027473568305 usec\nrounds: 51919"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "be0181133c523a8835e9f6f67f03d0d4cc214bc1",
          "message": "chore: catch or accept the last surviving mutants (merges PR #267, addresses #261)\n\nchore: catch or accept the last surviving mutants (addresses #261)\n\nTest which key a converted child has while the hook runs, that a reassigned\nattribute is converted with its name, and which argument pairs merges_trees\nwaits for. Record the five mutants that change nothing.\n\nAddresses #261\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1scZED5TUc83M26hEdd\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-24T22:21:39Z",
          "tree_id": "45253474d19d235b6e5a1bb403f205f0bbb16223",
          "url": "https://github.com/endavis/pydatatracker/commit/be0181133c523a8835e9f6f67f03d0d4cc214bc1"
        },
        "date": 1798151025069,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[100]",
            "value": 373.5802125266869,
            "unit": "iter/sec",
            "range": "stddev: 0.000029516129750535084",
            "extra": "mean: 2.6768013038928404 msec\nrounds: 385"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_build[1000]",
            "value": 37.26218850868217,
            "unit": "iter/sec",
            "range": "stddev: 0.00013064593533957435",
            "extra": "mean: 26.836856342106632 msec\nrounds: 38"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[100]",
            "value": 366.60470220537513,
            "unit": "iter/sec",
            "range": "stddev: 0.00003603600365227514",
            "extra": "mean: 2.7277336978612765 msec\nrounds: 374"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_build[1000]",
            "value": 35.13777114557771,
            "unit": "iter/sec",
            "range": "stddev: 0.002183423223840846",
            "extra": "mean: 28.459403297293537 msec\nrounds: 37"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[100]",
            "value": 12665.530566609985,
            "unit": "iter/sec",
            "range": "stddev: 0.000010783834224393376",
            "extra": "mean: 78.95445001224743 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_replace_child[1000]",
            "value": 6902.568860363609,
            "unit": "iter/sec",
            "range": "stddev: 0.000014974183391836367",
            "extra": "mean: 144.87359999293403 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[100]",
            "value": 13761.594143103566,
            "unit": "iter/sec",
            "range": "stddev: 0.000005886978207128395",
            "extra": "mean: 72.66599999979917 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_replace_child[1000]",
            "value": 7465.174029670219,
            "unit": "iter/sec",
            "range": "stddev: 0.000013825517872662809",
            "extra": "mean: 133.95535000597647 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[100]",
            "value": 13031.370417599823,
            "unit": "iter/sec",
            "range": "stddev: 0.00000621479336653683",
            "extra": "mean: 76.73790000239933 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_update_with_children[1000]",
            "value": 6810.963744511032,
            "unit": "iter/sec",
            "range": "stddev: 0.000018547722180293052",
            "extra": "mean: 146.82210000103169 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[100]",
            "value": 12757.152297325052,
            "unit": "iter/sec",
            "range": "stddev: 0.00001778423172066375",
            "extra": "mean: 78.38740000067901 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_extend_with_children[1000]",
            "value": 7018.6569940906065,
            "unit": "iter/sec",
            "range": "stddev: 0.00001403626357587783",
            "extra": "mean: 142.47739999859732 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[100]",
            "value": 329.1760158152096,
            "unit": "iter/sec",
            "range": "stddev: 0.00005352325766401462",
            "extra": "mean: 3.037888399990152 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_slice_assign_all[1000]",
            "value": 32.12351857817298,
            "unit": "iter/sec",
            "range": "stddev: 0.0001436529224706226",
            "extra": "mean: 31.12984019999203 msec\nrounds: 5"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[100]",
            "value": 45471.39053913827,
            "unit": "iter/sec",
            "range": "stddev: 0.000007478615561270514",
            "extra": "mean: 21.991849999380975 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_list_append_pop[1000]",
            "value": 47057.4948415987,
            "unit": "iter/sec",
            "range": "stddev: 0.00000836958965614442",
            "extra": "mean: 21.250600002531428 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[100]",
            "value": 5809.834248482835,
            "unit": "iter/sec",
            "range": "stddev: 0.00001244401473760673",
            "extra": "mean: 172.12194999558506 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_move_subtree[1000]",
            "value": 765.9510845267414,
            "unit": "iter/sec",
            "range": "stddev: 0.0000300422900357745",
            "extra": "mean: 1.305566399997815 msec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[100]",
            "value": 203630.73610866806,
            "unit": "iter/sec",
            "range": "stddev: 7.210918807027907e-7",
            "extra": "mean: 4.9108499979411135 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_lock_merge[1000]",
            "value": 86425.19461506067,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015790925833815775",
            "extra": "mean: 11.570700007723644 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[100]",
            "value": 232172.08616828828,
            "unit": "iter/sec",
            "range": "stddev: 5.868367806018495e-7",
            "extra": "mean: 4.307149995952386 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_unlink_step[1000]",
            "value": 82114.27848990863,
            "unit": "iter/sec",
            "range": "stddev: 0.0000052842146689788275",
            "extra": "mean: 12.178149992791987 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[4]",
            "value": 9394.667218970295,
            "unit": "iter/sec",
            "range": "stddev: 0.000005902630992227873",
            "extra": "mean: 106.44336586832345 usec\nrounds: 10266"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_build[8]",
            "value": 4481.00618612749,
            "unit": "iter/sec",
            "range": "stddev: 0.000014400917457672821",
            "extra": "mean: 223.1641641325663 usec\nrounds: 4801"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[4]",
            "value": 30165.503027530744,
            "unit": "iter/sec",
            "range": "stddev: 0.000010277312566627232",
            "extra": "mean: 33.15045000533701 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_depth_mutate_leaf[8]",
            "value": 23237.548162832434,
            "unit": "iter/sec",
            "range": "stddev: 0.0000044691486215846655",
            "extra": "mean: 43.03379999441859 usec\nrounds: 20"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[0]",
            "value": 98506.77206075897,
            "unit": "iter/sec",
            "range": "stddev: 0.00002609340345970162",
            "extra": "mean: 10.151586323255014 usec\nrounds: 121242"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[1]",
            "value": 67925.19782871236,
            "unit": "iter/sec",
            "range": "stddev: 0.000019336724997467733",
            "extra": "mean: 14.722077107846044 usec\nrounds: 92014"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[5]",
            "value": 37426.88117832176,
            "unit": "iter/sec",
            "range": "stddev: 0.00000420322048743536",
            "extra": "mean: 26.718763854125676 usec\nrounds: 45311"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_nested_setitem[10]",
            "value": 25346.096929574574,
            "unit": "iter/sec",
            "range": "stddev: 0.00003163847074034818",
            "extra": "mean: 39.45380635048272 usec\nrounds: 29982"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[100]",
            "value": 685.6854024289524,
            "unit": "iter/sec",
            "range": "stddev: 0.000032144215340142123",
            "extra": "mean: 1.4583947630467682 msec\nrounds: 709"
          },
          {
            "name": "tests/benchmarks/test_bench_children.py::test_bench_children_dict_lock_unlock[1000]",
            "value": 64.7536139871195,
            "unit": "iter/sec",
            "range": "stddev: 0.000636096761125355",
            "extra": "mean: 15.44315349254353 msec\nrounds: 67"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_default",
            "value": 610.5991669224768,
            "unit": "iter/sec",
            "range": "stddev: 0.000026019868243164904",
            "extra": "mean: 1.6377356114653239 msec\nrounds: 628"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_snapshots",
            "value": 194.82664931369982,
            "unit": "iter/sec",
            "range": "stddev: 0.000034578083753295443",
            "extra": "mean: 5.132768045452814 msec\nrounds: 198"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackeddict_actor",
            "value": 604.9525310433254,
            "unit": "iter/sec",
            "range": "stddev: 0.00002300597810445726",
            "extra": "mean: 1.6530222599041942 msec\nrounds: 631"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append",
            "value": 661.3133536832657,
            "unit": "iter/sec",
            "range": "stddev: 0.000043836210562556416",
            "extra": "mean: 1.5121424577779619 msec\nrounds: 675"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_capped",
            "value": 656.7095713808797,
            "unit": "iter/sec",
            "range": "stddev: 0.00001908547656759473",
            "extra": "mean: 1.522743147929571 msec\nrounds: 676"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[100]",
            "value": 92281.56946928693,
            "unit": "iter/sec",
            "range": "stddev: 0.000002229191780480606",
            "extra": "mean: 10.836400006534555 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[1000]",
            "value": 59034.897449086035,
            "unit": "iter/sec",
            "range": "stddev: 0.000004342636136138443",
            "extra": "mean: 16.93913334671985 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_append_with_history[10000]",
            "value": 20854.984862610658,
            "unit": "iter/sec",
            "range": "stddev: 0.000008041299493792793",
            "extra": "mean: 47.950166667002726 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[1000]",
            "value": 64506.973187501186,
            "unit": "iter/sec",
            "range": "stddev: 0.0000032846289814470545",
            "extra": "mean: 15.502200003917702 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[10000]",
            "value": 40889.3153542315,
            "unit": "iter/sec",
            "range": "stddev: 0.0000028463484816050273",
            "extra": "mean: 24.45626666371936 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_insert_front_no_children[20000]",
            "value": 22381.261811003806,
            "unit": "iter/sec",
            "range": "stddev: 0.000006483408232128205",
            "extra": "mean: 44.68023333288329 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[1000]",
            "value": 71152.09471075425,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029926356096662798",
            "extra": "mean: 14.054400001365744 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[10000]",
            "value": 23491.696081632144,
            "unit": "iter/sec",
            "range": "stddev: 0.000002624709244438754",
            "extra": "mean: 42.568233324876324 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_trackedlist_pop_front_no_children[20000]",
            "value": 12742.646536998014,
            "unit": "iter/sec",
            "range": "stddev: 0.000004369494691874213",
            "extra": "mean: 78.47663333488224 usec\nrounds: 30"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_monitored",
            "value": 17027.635538744,
            "unit": "iter/sec",
            "range": "stddev: 0.000004662375408576543",
            "extra": "mean: 58.728059907357064 usec\nrounds: 18779"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_update",
            "value": 72736.47719092567,
            "unit": "iter/sec",
            "range": "stddev: 0.000001672550666352369",
            "extra": "mean: 13.748260001307244 usec\nrounds: 200"
          },
          {
            "name": "tests/benchmarks/test_bench_trackedattr.py::test_bench_trackedattr_create_declared",
            "value": 55765.741819367075,
            "unit": "iter/sec",
            "range": "stddev: 0.000001832630573903037",
            "extra": "mean: 17.932156327071517 usec\nrounds: 59158"
          }
        ]
      }
    ]
  }
}