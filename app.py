"""Classify a support ticket. The default mode only previews an unsigned request."""

import argparse
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "https://llm.chutes.ai/v1/chat/completions"
EXAMPLE = "订单 TS-1205 已签收，商品少了一件，请安排补发。"


def request_for(ticket):
    config = json.loads((ROOT / "chutes.json").read_bytes())
    prompt = (ROOT / "prompt.txt").read_text("utf-8-sig").strip()
    if not ticket.strip() or len(ticket) > 180:
        raise ValueError("Use a short ticket (1–180 characters).")
    return {
        "model": config["model"],
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": ticket},
        ],
        "max_tokens": 512,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_object"},
        "stream": True,
        "stream_options": {"include_usage": True},
    }


def fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate field")
    return dict(pairs)


def parse_stream(lines):
    parts, finish, done = [], None, False
    for line in lines:
        if not line.startswith(b"data:"):
            continue
        event = line[5:].strip()
        if event == b"[DONE]":
            done = True
            break
        data = json.loads(event)
        if data.get("error"):
            raise ValueError("Inference failed")
        for choice in data.get("choices", []):
            parts.append((choice.get("delta") or {}).get("content") or "")
            finish = choice.get("finish_reason") or finish
    if not done or finish != "stop":
        raise ValueError("Incomplete response")
    out = json.loads("".join(parts), object_pairs_hook=fields)
    if (
        not isinstance(out, dict)
        or set(out) != {"category", "order_id", "urgent"}
        or out["category"]
        not in ("technical", "account", "billing", "refund", "delivery")
        or type(out["urgent"]) is not bool
        or (
            out["order_id"] is not None
            and (
                not isinstance(out["order_id"], str)
                or not re.fullmatch(r"TS-[0-9]{4}", out["order_id"])
            )
        )
    ):
        raise ValueError("Unexpected classification")
    return out


def classify(payload):
    import requests

    key = os.environ.get("CHUTES_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set CHUTES_API_KEY locally to use --send.")
    try:
        with requests.Session() as client:
            client.trust_env = False
            with client.post(
                URL,
                json=payload,
                stream=True,
                allow_redirects=False,
                timeout=(6, 30),
                headers={"Authorization": "Bearer " + key},
            ) as response:
                if response.status_code != 200:
                    raise SystemExit(
                        f"HTTP {response.status_code}. No automatic retry."
                    )
                return parse_stream(response.iter_lines(chunk_size=1))
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit(
            "Request or output validation failed. No automatic retry."
        ) from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ticket", nargs="?", default=EXAMPLE)
    parser.add_argument(
        "--send", action="store_true", help="Send one billable request to Chutes"
    )
    args = parser.parse_args()
    payload = request_for(args.ticket)
    print(
        json.dumps(
            classify(payload) if args.send else payload, ensure_ascii=False, indent=2
        )
    )
