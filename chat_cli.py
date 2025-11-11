#!/usr/bin/env python3
"""
Simple CLI to send chat prompts to a local vLLM server exposing the OpenAI API.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Chat interactively with a local vLLM server."
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        help="User message to send when running in one-off mode. Optional in --repl.",
    )
    parser.add_argument(
        "--model",
        help="Model name to pass to the OpenAI-compatible endpoint (leave empty to let the server decide).",
    )
    parser.add_argument(
        "--system",
        default=None,
        help="Optional system message to include at the start of the conversation.",
    )
    parser.add_argument(
        "--url",
        default="http://0.0.0.0:8000/v1/chat/completions",
        help="Chat completions endpoint for your vLLM server.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="HTTP request timeout in seconds (default: 60).",
    )
    parser.add_argument(
        "--repl",
        action="store_true",
        help="Enable interactive chat (REPL). Defaults to single request mode.",
    )
    return parser


def build_payload(model: str | None, messages: list[dict]) -> dict:
    if not model:
        return {"messages": messages}
    return {"model": model, "messages": messages}


def send_request(url: str, payload: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()
    return json.loads(body.decode("utf-8"))


def extract_message(response_json: dict) -> str:
    choices = response_json.get("choices") or []
    if not choices:
        raise ValueError("No choices returned from server.")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if content is None:
        raise ValueError("Response does not contain message content.")
    return content


def chat_round(args: argparse.Namespace, messages: list[dict]) -> bool:
    payload = build_payload(args.model, messages)
    try:
        response_json = send_request(args.url, payload, args.timeout)
        content = extract_message(response_json)
        print(f"vLLM: {content}")
        messages.append({"role": "assistant", "content": content})
        return True
    except urllib.error.HTTPError as exc:
        sys.stderr.write(
            f"HTTP error {exc.code} from {args.url}: {exc.reason}\n"
        )
        try:
            detail = exc.read().decode("utf-8")
        except Exception:  # pragma: no cover - best effort
            detail = None
        if detail:
            sys.stderr.write(detail + "\n")
    except urllib.error.URLError as exc:
        sys.stderr.write(f"Failed to reach {args.url}: {exc.reason}\n")
    except ValueError as exc:
        sys.stderr.write(f"Invalid response: {exc}\n")
    except json.JSONDecodeError:
        sys.stderr.write("Server returned invalid JSON.\n")
    return False


def interactive_chat(args: argparse.Namespace) -> int:
    messages: list[dict] = []
    if args.system:
        messages.append({"role": "system", "content": args.system})

    pending_prompt = args.prompt.strip() if args.prompt else None
    exit_commands = {"exit", "quit", ":q"}

    while True:
        if not pending_prompt:
            try:
                pending_prompt = input("You: ").strip()
            except EOFError:
                print()
                break
        if not pending_prompt:
            continue
        if pending_prompt.lower() in exit_commands:
            break

        messages.append({"role": "user", "content": pending_prompt})
        if not chat_round(args, messages):
            messages.pop()  # drop the user entry so they can retry safely
            return 1
        pending_prompt = None

    return 0


def single_turn_chat(args: argparse.Namespace) -> int:
    if not args.prompt:
        sys.stderr.write("A prompt is required in single request mode.\n")
        return 1

    messages: list[dict] = []
    if args.system:
        messages.append({"role": "system", "content": args.system})
    messages.append({"role": "user", "content": args.prompt})
    return 0 if chat_round(args, messages) else 1


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if not args.repl and not args.prompt:
        parser.error("prompt is required unless --repl is set")
    if args.repl and args.prompt is None:
        print("Interactive mode. Type 'exit' to quit.")
    return interactive_chat(args) if args.repl else single_turn_chat(args)


if __name__ == "__main__":
    sys.exit(main())
