# MOHSEN Model Lab — local data and training guide

## Install the optional training dependency

Core/Admin users should keep using the lightweight installation:

    python -m pip install -e ".[core,admin]"

For the owner's low-memory Intel CPU PC, install the CPU-only PyTorch wheel rather than a CUDA-enabled build:

    python -m pip install torch==2.10.0+cpu --extra-index-url https://download.pytorch.org/whl/cpu

The CPU wheel is separate from the project extras. The project also exposes a general-purpose training extra. This provides the `mohsen-train` and `mohsen-generate` console entry points:

    python -m pip install -e ".[training]"

That extra is optional and is not part of the default, Core, or Admin extras. On some platforms, the default PyPI PyTorch wheel may pull large CUDA runtime packages; use the CPU-only command above on machines without a supported NVIDIA GPU.

## Accepted owner-supplied data

The importer reads only a local file explicitly selected by its path. It does not fetch URLs, crawl websites, extract archives, or download corpora.

Supported formats:

- UTF-8 .txt / .text: treated as one text record.
- UTF-8 .jsonl: one JSON object per non-empty line, with a required non-empty text string and optional string source and license fields.

Example JSONL:

    {"text":"مرحبا بالعالم","source":"owner-written notes","license":"owner-provided"}
    {"text":"Hello world","source":"owner-written notes","license":"owner-provided"}

The importer rejects invalid UTF-8, malformed JSON, unknown fields, empty text, unsupported extensions, and files/records beyond conservative size limits. Source and license are recorded as user-supplied metadata only; MOHSEN does not independently verify provenance, rights, consent, privacy, or factual quality. Review those matters before training. Do not include passwords, API keys, private identifiers, or data you are not entitled to use.

## Run a short experiment

    python -m mohsen_core.training.cli ./datasets/my-reviewed-corpus.jsonl --steps 100 --validation-fraction 0.1 --checkpoint ./checkpoints/mohsen-small.pt --device cpu

On Windows PowerShell, place the command on one line. The default low-resource configuration is intentionally small. Before training, the CLI creates a deterministic held-out validation split using the selected seed. JSONL records are assigned as whole records; a single .txt/.text record is divided at a nearby whitespace boundary. The program prints a hardware summary, dataset counts (not dataset contents), split counts, training and validation losses, and the checkpoint path. Use `--validation-fraction` to change the held-out portion. A very small dataset may not contain enough bytes in both partitions for the selected sequence length; in that case, reduce the model's sequence length or provide more approved text rather than silently evaluating on training data.

Resume from a trusted checkpoint and save the continued training state:

    python -m mohsen_core.training.cli ./datasets/my-reviewed-corpus.jsonl --steps 100 --resume ./checkpoints/mohsen-small.pt --checkpoint ./checkpoints/mohsen-small-resumed.pt

The step count is additional training for that invocation. Checkpoint format 2 stores model and optimizer states plus Python, Torch CPU, available CUDA, and batch-generator RNG states. The CLI passes the same batch generator into training and checkpoint saving, so a resumed CPU run continues the sampling/dropout random stream. Exact equality is intended for the same software, model configuration, and compatible CPU/CUDA device setup. MPS-specific RNG state is not included, so MPS resume is not marked as an exact RNG restore. Checkpoints from the older format 1 remain loadable but lack saved RNG state and therefore cannot guarantee exact continuation. The training result reports whether all required RNG states were restored.

## Experimental text sampling

A checkpoint can be used to sample a short continuation from the tiny byte-level model. This is a research/debugging path, not an assistant-quality feature. Sampling always requires the explicit `--allow-experimental-output` acknowledgement and prints a warning in its JSON result.

Using the installed console command:

    mohsen-generate ./checkpoints/mohsen-small.pt --prompt "مرحبا" --max-new-tokens 80 --temperature 0.8 --top-k 40 --allow-experimental-output

Or run the module from the repository environment:

    python -m mohsen_core.training.generate_cli ./checkpoints/mohsen-small.pt --prompt "Hello" --max-new-tokens 80 --allow-experimental-output

Options include `--device cpu|cuda|mps`, `--seed`, `--temperature`, and `--top-k`. Set `--temperature 0` for deterministic greedy decoding. The sampler uses the checkpoint's model configuration, excludes PAD/BOS from sampled output, stops on EOS, and returns only the newly generated continuation. It does not change Core's free-form chat route: `/api/v1/chat` continues to return `503 model_not_ready`.

The small decoder, byte tokenizer, and local training path have not yet demonstrated useful Arabic/English conversation. Random or lightly trained weights can produce gibberish, invalid fragments, repetition, or misleading statements. Do not use generated output as factual, medical, legal, or other decision-making advice. A real corpus, held-out benchmarks, human evaluation, and a separate integration review are required before considering any assistant-chat integration.

## Verification

Run the test suite after installing PyTorch and the project development dependencies:

    python -m pip install -e ".[core,admin,dev]"
    python -m pytest

The synthetic smoke test uses a repeated bilingual string generated inside the test. It checks that the forward pass works and that training reduces loss on that exact toy sequence. It is not a held-out benchmark, language understanding test, or evidence of useful conversation ability. The CLI's validation loss is computed on data excluded from training using up to 16 deterministic, evenly spaced byte windows across the validation partition. It remains a basic next-byte loss measurement rather than a full-corpus perplexity report or a human-rated language-quality evaluation.

## Compute expectations and owner action

The current lightweight PC can run the tiny CPU smoke test and may run small experiments slowly. It cannot realistically pretrain a broadly useful multilingual language model from scratch. Real training requires:

1. a reviewed, legally usable, owner-supplied Arabic/English dataset with enough scale and quality;
2. a validation split and an agreed evaluation set that is not used for training;
3. an appropriate GPU/VRAM budget and storage estimate;
4. explicit owner approval before any remote compute or dataset transfer is implemented.

No dataset, checkpoint, or private training content is uploaded by this prototype. Runtime data and checkpoints are covered by .gitignore patterns.
