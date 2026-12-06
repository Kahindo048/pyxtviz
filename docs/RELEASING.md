# Releasing pyxtviz

Same procedure as `pyxtpanel`, whose first release (0.0.1, 18/11/2026) went through it. A release is made by pushing a tag. GitHub runs the full test matrix, builds the package, publishes it on PyPI and creates the GitHub release; nothing is uploaded from a personal computer, and no password or token is stored anywhere (PyPI "trusted publishing"). The workflows are in `.github/workflows/`: `ci.yml` (checks on every push and pull request, called again by the release) and `release.yml`.

## One-time setup (done for `pyxtviz` before 0.0.1, plan item A.1.5)

1. **The GitHub repository.** Create `pyxtviz` under the account that owns the other packages (`Kahindo048`) and push `main`. The links of the README and `pyproject.toml` assume `github.com/Kahindo048/pyxtviz`.
2. **The environment.** In the repository: *Settings, Environments*, create `pypi` (and `testpypi` if you want a rehearsal). On `pypi`, add yourself as a *required reviewer*: a tag then waits for one click before anything is published (this protection needs a public repository or a paid plan).
3. **Trusted publisher on PyPI.** The project does not exist yet, so use a *pending publisher*: on pypi.org, *Your account, Publishing, Add a new pending publisher*, tab **GitHub**, with project name `pyxtviz`, owner `Kahindo048`, repository `pyxtviz`, workflow `release.yml`, environment `pypi`. A single wrong field gives `invalid-publisher` at the first publication (nothing is harmed; correct the field and run again).
4. **Protect `main`.** *Settings, Branches*: require the `CI` checks (`Quality`, `Tests`, `Build`) to pass before merging.

## Each release

1. **Version.** Change it in the three places that must agree (`tests/test_release_files.py` fails if they differ): `pyproject.toml`, `CITATION.cff`, `src/pyxtviz/_version.py` (and the version check of `tests/test_package.py`).
2. **Changelog.** In `CHANGELOG.md`, rename `[Unreleased]` to `[X.Y.Z] - date` and open a new `[Unreleased]`.
3. **Locally**, as in CONTRIBUTING: `ruff check . && ruff format --check . && mypy && lint-imports`, `pytest`, `python -m tools.avancement --check`, then `python -m build` and `python -m twine check dist/*`.
4. **Branch and pull request.** All the work is on a branch `dev/X.Y.Z`; open the pull request, wait for the 12 jobs, merge.
5. **Tag**, on the merge commit of `main`, whose CI run is green: `git tag vX.Y.Z` then `git push origin vX.Y.Z`. The tag must be the version of `pyproject.toml` with a `v` in front; the workflow refuses it otherwise. A tag with `rc`, `a`, `b` or `dev` in it creates a GitHub *pre-release*.
6. **Check.** The PyPI page (the README is its description), `pip install pyxtviz` in a clean environment, `python -I tools/smoke_install.py`, and the GitHub release with the two files attached.

TestPyPI is optional: it is a separate index and a separate account, so a number used there is still free on PyPI. Without it, a bad release costs its number on PyPI (below), nothing more.

## If something goes wrong

* **A red build.** Nothing is published: `release.yml` starts with the whole CI.
* **A bad release already on PyPI.** A file cannot be replaced or re-uploaded under the same version, not even after the release is deleted: the number is lost for good. Prefer *yanking* to deleting (*Manage, Releases, Yank*): the release stays installable by exact version, so nobody who pinned it breaks, but `pip install pyxtviz` no longer chooses it. Then publish the next number.
* **The publish job is refused** (`invalid-publisher`): the workflow name, the environment or the repository in the trusted-publisher form on PyPI does not match `release.yml`, `pypi` and the repository that ran it.

## Order with `pyxtpanel`

`pyxtviz` depends on `pyxtpanel` from a version that carries the extension contract (plan block B). Publish `pyxtpanel` first, then `pyxtviz`, then (point B.1.4) the version of `pyxtpanel` whose `plot` extra installs `pyxtviz`. `pyxtviz` 0.0.1 is on PyPI (6 December 2026); the next release of `pyxtpanel` (0.0.5, branch `dev/0.0.5`) is the one whose `plot` extra requires it, so it must be published after `pyxtviz` and never before.

The CI of `pyxtviz` tries it against the oldest `pyxtpanel` it accepts (the `minimum` job pins 0.0.4), the latest published one (the other test jobs) and the `main` branch of `pyxtpanel` (the job `pyxtpanel-branch`, which does not block a release: a red job there means that a change of `pyxtpanel` or of `pyxtviz` broke the other, to be fixed in the one at fault).
