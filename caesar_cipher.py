#!/usr/bin/env python3
# -- coding: utf-8 --
"""
Interactive tool: encrypt/decrypt/brute-force text, and encrypt/decrypt images.

Text -> Caesar cipher (shift integer)
Image -> Bytewise XOR on each RGB channel (key 0..255)

Usage: python encrypt_tool_with_bruteforce.py
Follow the prompts.
"""

import sys
from pathlib import Path
import string

try:
    from PIL import Image
except Exception:
    Image = None

ALPHA_LOWER = string.ascii_lowercase
ALPHA_UPPER = string.ascii_uppercase
ALPHA_LEN = 26


# ---------- Text (Caesar) helpers ----------
def shift_char(ch: str, shift: int) -> str:
    if ch.islower():
        return ALPHA_LOWER[(ALPHA_LOWER.index(ch) + shift) % ALPHA_LEN]
    if ch.isupper():
        return ALPHA_UPPER[(ALPHA_UPPER.index(ch) + shift) % ALPHA_LEN]
    return ch

def caesar_encrypt(text: str, shift: int) -> str:
    shift = shift % ALPHA_LEN
    return ''.join(shift_char(c, shift) for c in text)

def caesar_decrypt(text: str, shift: int) -> str:
    return caesar_encrypt(text, -shift)

def caesar_bruteforce(text: str):
    """Yield tuples (shift, candidate_plaintext) for shifts 0..25."""
    for s in range(ALPHA_LEN):
        yield s, caesar_decrypt(text, s)


# ---------- Image helpers (XOR) ----------
def ensure_pillow():
    if Image is None:
        raise RuntimeError("Pillow not installed. Run: pip install pillow")

def xor_image_file(in_path: Path, out_path: Path, key: int):
    """XOR each R,G,B byte of the image with key (0..255). Preserves format & size."""
    ensure_pillow()
    key &= 0xFF
    with Image.open(in_path) as img:
        fmt = img.format
        rgb = img.convert("RGB")
        px = rgb.load()
        w, h = rgb.size
        for x in range(w):
            for y in range(h):
                r, g, b = px[x, y]
                px[x, y] = (r ^ key, g ^ key, b ^ key)
        rgb.save(out_path, format=fmt)


# ---------- Interactive UI ----------
def prompt_choice(prompt, choices):
    """Prompt until user enters a valid choice (choices is list of strings)."""
    choices_lower = [c.lower() for c in choices]
    while True:
        ans = input(prompt).strip().lower()
        if ans in choices_lower:
            return ans
        print(f"Please enter one of: {', '.join(choices)}")


def read_text_from_stdin_until_blank():
    print("\nPaste/type your text. When finished, press Enter on an empty line to stop:")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines)


def read_text_input():
    print("\nHow will you provide the text?")
    print("1) Type/paste the text now (end with an empty line)")
    print("2) Provide a path to a .txt file")
    c = prompt_choice("Enter 1 or 2: ", ["1", "2"])
    if c == "1":
        return read_text_from_stdin_until_blank()
    else:
        p = Path(input("Enter the path to the .txt file: ").strip()).expanduser()
        if not p.exists():
            raise FileNotFoundError(f"File not found: {p}")
        return p.read_text(encoding="utf-8", errors="replace")


def write_output_string(s: str, outfile: Path | None):
    if outfile:
        outfile.write_text(s, encoding="utf-8")
        print(f"✅ Wrote output to: {outfile}")
    else:
        print("\n---- Result ----")
        print(s)
        print("---- End ----\n")


def run_text_flow():
    op = prompt_choice("\nEncrypt, decrypt, or brute? (enter 'encrypt', 'decrypt', or 'brute'): ",
                       ["encrypt", "decrypt", "brute"])
    content = read_text_input()

    if op in ("encrypt", "decrypt"):
        while True:
            try:
                shift = int(input("Enter integer shift (e.g. 3): ").strip())
                break
            except ValueError:
                print("Please enter an integer for the shift.")
        if op == "encrypt":
            out = caesar_encrypt(content, shift)
        else:
            out = caesar_decrypt(content, shift)
        out_choice = prompt_choice("Output to screen or file? (screen/file): ", ["screen", "file"])
        if out_choice == "file":
            out_path = Path(input("Enter output filename (e.g. out.txt): ").strip()).expanduser()
            write_output_string(out, out_path)
        else:
            write_output_string(out, None)

    else:  # brute
        results = list(caesar_bruteforce(content))
        # Prepare a readable text output with all candidates
        lines = []
        for s, cand in results:
            lines.append(f"{s:2d} -> {cand}")
        out_all = "\n".join(lines)
        out_choice = prompt_choice("Show results on screen or save to file? (screen/file): ", ["screen", "file"])
        if out_choice == "file":
            out_path = Path(input("Enter output filename (e.g. candidates.txt): ").strip()).expanduser()
            write_output_string(out_all, out_path)
        else:
            write_output_string(out_all, None)


def run_image_flow():
    ensure_pillow()
    op = prompt_choice("\nEncrypt or decrypt image? (enter 'encrypt' or 'decrypt'): ", ["encrypt", "decrypt"])
    in_path = Path(input("Enter path to image (PNG/JPG/etc): ").strip()).expanduser()
    if not in_path.exists():
        raise FileNotFoundError(f"File not found: {in_path}")

    while True:
        try:
            key = int(input("Enter numeric key (0..255) — same key decrypts what you encrypt: ").strip())
            if 0 <= key <= 255:
                break
            else:
                print("Key must be between 0 and 255.")
        except ValueError:
            print("Please enter an integer (0..255).")

    out_default = in_path.with_name(in_path.stem + ("_enc" if op == "encrypt" else "_dec") + in_path.suffix)
    out_choice = input(f"Output filename (press Enter to use '{out_default}'): ").strip()
    out_path = Path(out_choice) if out_choice else out_default

    xor_image_file(in_path, out_path, key)
    print(f"✅ Saved result to {out_path} (format preserved).")


def main():
    print("\n=== Welcome — Text & Image Encryptor (interactive) ===")
    print("Only use with files you own or have permission to test.\n")
    typ = prompt_choice("Do you want to work with text or image? (enter 'text' or 'image'): ", ["text", "image"])
    try:
        if typ == "text":
            run_text_flow()
        else:
            run_image_flow()
    except Exception as e:
        print("Error:", e)


if __name__ == "__main__":
    main()