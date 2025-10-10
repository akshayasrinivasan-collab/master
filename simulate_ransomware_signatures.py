#!/usr/bin/env python3
"""
Simulate ransomware 'malicious signature' files for safe testing purposes.

This script creates harmless files that resemble common ransomware indicators:
- Ransom note filenames (e.g., README_FOR_DECRYPT.txt)
- Files with suspicious double extensions (e.g., invoice.pdf.locked)

USAGE EXAMPLES
  Interactive prompts:
    python3 simulate_ransomware_signatures.py

  Non-interactive:
    python3 simulate_ransomware_signatures.py --count 25 --path /tmp/ransom-sim

SAFETY
- This does NOT encrypt or modify existing files.
- It only creates new, harmless files with simulated content and names.
- If a filename would collide, a numeric suffix is added unless --force is used.
"""
from __future__ import annotations

import argparse
import base64
import os
from pathlib import Path
import random
import sys
import textwrap
import uuid
from typing import Iterable, List, Tuple


RANSOM_NOTE_FILENAMES: List[str] = [
    "README_FOR_DECRYPT.txt",
    "HOW_TO_DECRYPT_FILES.txt",
    "DECRYPT_INSTRUCTIONS.txt",
    "RECOVER_FILES.txt",
    "!!!_ALL_YOUR_FILES_ARE_ENCRYPTED_!!!.txt",
]

LIKELY_ORIGINAL_EXTENSIONS: List[str] = [
    ".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".jpg", ".png", ".zip", ".sql", ".db",
]

ENCRYPTED_EXTENSIONS: List[str] = [
    ".locked", ".encrypted", ".crypt", ".enc", ".crypted",
]

SAMPLE_BASENAMES: List[str] = [
    "invoice", "report", "backup", "contract", "statement", "payroll",
    "database", "archive", "presentation", "spreadsheet", "document", "photo",
]


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create harmless simulated ransomware signature files",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Total number of files to create (interactive prompt if omitted)",
    )
    parser.add_argument(
        "--path",
        type=str,
        default=None,
        help="Target directory where files will be created (prompt if omitted)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files if names collide",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducible names/content",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be created without writing any files",
    )
    parser.add_argument(
        "--max-count",
        type=int,
        default=1000,
        help="Safety cap to avoid creating an excessive number of files",
    )
    return parser.parse_args(argv)


def prompt_if_missing(args: argparse.Namespace) -> Tuple[int, Path]:
    count = args.count
    target_path_str = args.path

    if count is None:
        raw = input("Enter number of signature files to create: ").strip()
        if not raw.isdigit():
            sys.exit("Error: count must be a positive integer.")
        count = int(raw)

    if count <= 0:
        sys.exit("Error: count must be greater than 0.")

    if target_path_str is None:
        target_path_str = input("Enter target directory path: ").strip()
        if not target_path_str:
            sys.exit("Error: target directory path is required.")

    return count, Path(target_path_str)


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def generate_ransom_note_content(note_name: str) -> str:
    content = f"""
    SIMULATED RANSOM NOTE (TEST ONLY)

    This file, {note_name}, was generated for SAFE TESTING PURPOSES ONLY.
    No real ransomware is involved; no files were encrypted or modified.

    Typical note text might say:

    All your files have been encrypted.
    To recover your files, follow the instructions below.

    IMPORTANT: This is a simulation for detection/response testing.
    """
    return textwrap.dedent(content).strip() + "\n"


def generate_encrypted_like_filename() -> str:
    base = random.choice(SAMPLE_BASENAMES)
    orig_ext = random.choice(LIKELY_ORIGINAL_EXTENSIONS)
    enc_ext = random.choice(ENCRYPTED_EXTENSIONS)
    # Short unique token to avoid collisions and look realistic
    token = uuid.uuid4().hex[:8]
    return f"{base}_{token}{orig_ext}{enc_ext}"


def generate_encrypted_like_content(display_name: str, approx_size: int = 2048) -> bytes:
    header = (
        f"SIMULATED ENCRYPTED CONTENT\n"
        f"Filename: {display_name}\n"
        f"This is NOT real encryption.\n\n"
    ).encode("utf-8")

    # Fill out with base64-encoded random-ish bytes to look noisy
    remaining = max(0, approx_size - len(header))
    # Generate pseudo-random data from UUIDs (no external RNG needed beyond random)
    chunks: List[bytes] = []
    while sum(len(c) for c in chunks) < remaining:
        raw = uuid.uuid4().bytes + uuid.uuid4().bytes
        b64 = base64.b64encode(raw) + b"\n"
        chunks.append(b64)

    body = b"".join(chunks)[:remaining]
    return header + body


def resolve_output_path(base_dir: Path, name: str, overwrite: bool) -> Path:
    candidate = base_dir / name
    if overwrite or not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    # If name has double extensions, Path.suffix only returns the last one.
    # Keep it simple: append numeric suffix before the last suffix.
    # Example: invoice.pdf.locked -> invoice.pdf (stem) + _1 + .locked (suffix)
    counter = 1
    while True:
        numbered = base_dir / f"{stem}_{counter}{suffix}"
        if not numbered.exists():
            return numbered
        counter += 1


def plan_files_to_create(total: int) -> List[Tuple[str, bool]]:
    """
    Return a list of (name, is_note) pairs of length `total`.
    We mix in some ransom notes among encrypted-like files.
    """
    if total <= 0:
        return []

    # Aim ~20% notes, but always at least 1 when total >= 1
    note_target = max(1, total // 5)
    note_names = RANSOM_NOTE_FILENAMES.copy()
    random.shuffle(note_names)

    planned: List[Tuple[str, bool]] = []

    # Add notes up to the target (cycle names if needed)
    for i in range(note_target):
        planned.append((note_names[i % len(note_names)], True))

    # Fill remaining with encrypted-like filenames
    while len(planned) < total:
        planned.append((generate_encrypted_like_filename(), False))

    # Shuffle final order for realism
    random.shuffle(planned)
    return planned


def create_simulated_files(
    target_dir: Path,
    planned: Iterable[Tuple[str, bool]],
    overwrite: bool,
    dry_run: bool,
) -> List[Path]:
    created_paths: List[Path] = []
    for name, is_note in planned:
        out_path = resolve_output_path(target_dir, name, overwrite)

        if dry_run:
            print(f"[dry-run] Would create: {out_path}")
            created_paths.append(out_path)
            continue

        if is_note:
            content = generate_ransom_note_content(name)
            out_path.write_text(content, encoding="utf-8")
        else:
            blob = generate_encrypted_like_content(name)
            out_path.write_bytes(blob)

        created_paths.append(out_path)

    return created_paths


def main(argv: List[str]) -> int:
    args = parse_args(argv)

    if args.seed is not None:
        random.seed(args.seed)

    count, target_dir = prompt_if_missing(args)

    if count > args.max_count:
        print(
            f"Requested count {count} exceeds safety cap {args.max_count}. "
            f"Limiting to {args.max_count}.",
            file=sys.stderr,
        )
        count = args.max_count

    ensure_directory(target_dir)

    plan = plan_files_to_create(count)

    created = create_simulated_files(
        target_dir=target_dir,
        planned=plan,
        overwrite=bool(args.force),
        dry_run=bool(args.dry_run),
    )

    if args.dry_run:
        print(f"[dry-run] Planned {len(created)} files in: {target_dir}")
    else:
        print(f"Created {len(created)} simulated signature files in: {target_dir}")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        raise SystemExit("Interrupted by user")
