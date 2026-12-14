"""Command-line entry point for explicitly experimental MOHSEN text sampling."""

from __future__ import annotations

import argparse
import json

import torch

from ..modeling.generation import (
    EXPERIMENTAL_GENERATION_WARNING,
    generate_text,
    load_generation_checkpoint,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate an experimental continuation from a local MOHSEN checkpoint"
    )
    parser.add_argument("checkpoint", help="local trusted MOHSEN checkpoint (.pt)")
    parser.add_argument("--prompt", required=True, help="UTF-8 prompt text")
    parser.add_argument("--max-new-tokens", type=int, default=80)
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.8,
        help="0 selects greedy decoding; a positive value samples from the model",
    )
    parser.add_argument("--top-k", type=int, default=40)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", choices=("cpu", "cuda", "mps"), default="cpu")
    parser.add_argument(
        "--allow-experimental-output",
        action="store_true",
        help="required acknowledgement that output is unverified and may be gibberish",
    )
    args = parser.parse_args()

    if not args.allow_experimental_output:
        parser.error(
            "generation is experimental; pass --allow-experimental-output to acknowledge "
            "that this small model is not a verified assistant"
        )
    if args.seed < 0:
        parser.error("--seed must be non-negative")

    selected_device = torch.device(args.device)
    torch.manual_seed(args.seed)
    if selected_device.type == "cuda":
        if not torch.cuda.is_available():
            parser.error("CUDA was requested but is not available")
        torch.cuda.manual_seed_all(args.seed)
        generator = torch.Generator(device=selected_device).manual_seed(args.seed)
    elif selected_device.type == "mps":
        if not torch.backends.mps.is_available():
            parser.error("MPS was requested but is not available")
        generator = None
    else:
        generator = torch.Generator(device="cpu").manual_seed(args.seed)

    try:
        model, checkpoint_info = load_generation_checkpoint(
            args.checkpoint,
            device=selected_device,
        )
        generated = generate_text(
            model,
            args.prompt,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
            top_k=args.top_k,
            generator=generator,
        )
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        parser.error(str(exc))

    print(
        json.dumps(
            {
                "warning": EXPERIMENTAL_GENERATION_WARNING,
                "checkpoint": checkpoint_info,
                "prompt": args.prompt,
                "generated_text": generated,
                "sampling": {
                    "max_new_tokens": args.max_new_tokens,
                    "temperature": args.temperature,
                    "top_k": args.top_k,
                    "seed": args.seed,
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
