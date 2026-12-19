# repo-to-prompt-lite: turn a Git repo into one LLM prompt that fits your context window

```
uvx repo-to-prompt-lite .                                  # prints the digest; summary goes to stderr
uvx repo-to-prompt-lite . --max-tokens 60000 --format xml -o prompt.xml
uvx repo-to-prompt-lite https://github.com/owner/repo/tree/feature/x/src --format md
```

- **Git decides what is ignored.** In a repo the file list is `git ls-files --cached --others --exclude-standard`, so every `.gitignore` rule behaves exactly as in git. Folders outside git use a small gitwildmatch subset.
- **Branches done right.** URLs are cloned with `git clone --depth 1 --single-branch --branch <ref>`; `/tree/<ref>/<path>` is matched against `git ls-remote` (longest ref wins, so `feature/x` works) and the checked-out ref is verified. Private repos go through your own git credentials; there is no token flag.
- **Fits the window.** `--max-tokens N` keeps README, manifests and entry points first, then source, then tests and docs, then lockfiles and generated files; big files keep their head and tail; the footer lists what was dropped. Tokens are estimated offline (characters / 4, or `tiktoken` if it is installed).
- **Text detection that does not misfire.** A NUL byte or a failed UTF-8 decode in the first 8 KB is binary; known text extensions (`.md`, `.txt`, ...) never are.
- **Secret-safe by default.** `.env*`, keys and credential files are skipped; AWS, GitHub, Slack, Google, Stripe, OpenAI/Anthropic keys, JWTs and private-key blocks are replaced by `[REDACTED:kind]` and counted. `--no-redact` turns this off.
- **No dependencies** besides Python and `git`; works offline on local folders. `from repo_to_prompt_lite import pack` gives a small synchronous API.

Exit codes: 0 ok, 2 bad source or arguments, 3 git missing.

## Limits

- Not run against a real network clone in this build environment; the branch and subfolder logic is written for `git ls-remote` output and a local `file://` repository.
- Redaction is pattern based and will miss secrets with no recognisable shape; read the digest before you paste it somewhere.
- Submodules are not followed; no semantic search, embeddings or LLM summaries.

MIT licensed.
