# vLLM Chat CLI

Simple Python CLI that talks to a vLLM server exposing the OpenAI-compatible
`/v1/chat/completions` endpoint (defaults to `http://0.0.0.0:8000/v1`).

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt  # if you add dependencies later
```

For PyPI packaging, add a `pyproject.toml`, run `python -m build`, then upload
with `python -m twine upload dist/*`. After publishing, users can run
`pip install <package-name>` and get the CLI as a console script.

## Usage

```bash
# single call
python chat_cli.py "Hello there!"

# interactive chat (type "exit" to quit)
python chat_cli.py --repl
python chat_cli.py --repl "Start with this prompt"
```

### Options

- `--model`: Explicit model name to send (leave empty to let the server decide).
- `--system`: Optional system prompt prepended to history.
- `--url`: Override the chat completions endpoint.
- `--timeout`: HTTP timeout in seconds (default `60`).
- `--repl`: Enable REPL mode; otherwise the CLI exits after one response.

Single request mode prints one assistant reply and exits. REPL mode keeps the
entire conversation so each turn has the previous context. Errors are reported
to stderr.

## Notes

- The script uses only the Python standard library (no extra deps required).
- When packaging, remember to include `README.md` and a license so PyPI renders
  the project page correctly.
