#!/usr/bin/env python3
"""Reaplica o rebrand coded-V1 em um binario do OpenCode.

As substituicoes preservam o tamanho em bytes (8 -> 8), o que e seguro
para o bytecode do Bun. Pensado para o binario instalado via curl em
~/.opencode/bin/opencode.

Uso:
  rebrand.py <binario>           aplica o rebrand no arquivo (atomico)
  rebrand.py --check <binario>   apenas reporta o que seria trocado
"""
import base64
import os
import sys

OLD_LOGO = base64.b64decode("EwAAAFz1bQCIJYAlgCWIJSAAiCWAJYAliCUgAIglgCWAJYglIACIJYAlgCWEJQAAEwAAAFgd4wCIJV8AXwCIJSAAiCVfAF8AiCUgAIglXgBeAF4AIACIJV8AXwCIJQAAEwAAAJrbzgCAJYAlgCWAJSAAiCWAJYAlgCUgAIAlgCWAJYAlIACAJX4AfgCAJQAAEwAAADiFhgAgACAAIAAgACAAIAAgACAAIAAgACAAIAAgAIQlIAAgACAAIAAgAAAAEwAAAFaSiQCIJYAlgCWAJSAAiCWAJYAliCUgAIglgCWAJYglIACIJYAlgCWIJQAAEwAAANZ9ywCIJV8AXwBfACAAiCVfAF8AiCUgAIglXwBfAIglIACIJV4AXgBeAAAAEwAAANEn0QCAJYAlgCWAJSAAgCWAJYAlgCUgAIAlgCWAJYAlIACAJYAlgCWAJQAABA==")
NEW_LOGO = base64.b64decode("EwAAAFz1bQCIJYAlgCWAJSAAiCWAJYAliCUgAIglgCWAJYglIACIJYAlgCWIJQAAEwAAAFgd4wCIJV8AXwBfACAAiCVfAF8AiCUgAIglXwBfAIglIACIJV4AXgBeAAAAEwAAAJrbzgCAJYAlgCWAJSAAgCWAJYAlgCUgAIAlgCWAJYAlIACAJYAlgCWAJQAAEwAAADiFhgAgACAAIACEJSAAIAAgACAAIAAgACAAIAAgACAAIAAgACAAIAAgAAAAEwAAAFaSiQCIJYAlgCWIJSAAIAAgACAAIACIJV8AXwCIJSAAIAAgAIglIAAgAAAAEwAAANZ9ywCIJV8AXwCIJSAAXwBfAF8AXwAgAIglXwBfAIglIAAgAIgliCUgAAAAEwAAANEn0QCAJYAlgCWAJSAAIAAgACAAIACAJYAlIAAgAIAlgCWAJYAlIAAgAAAABA==")

PHRASES = [
    ("run opencode upgrade again.", "run coded-V1 upgrade again."),
    ("run opencode to use the new version.", "run coded-V1 to use the new version."),
    ("Login with opencode", "Login with coded-V1"),
]


def rules():
    out = []
    for old, new in PHRASES:
        out.append((old.encode(), new.encode()))
        out.append((old.encode("utf-16-le"), new.encode("utf-16-le")))
    out.append(("OpenCode".encode(), "Coded-V1".encode()))
    out.append(("OpenCode".encode("utf-16-le"), "Coded-V1".encode("utf-16-le")))
    out.append((OLD_LOGO, NEW_LOGO))
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    check = "--check" in sys.argv
    if len(args) != 1:
        print("Uso: rebrand.py [--check] <binario>", file=sys.stderr)
        return 2
    path = args[0]

    with open(path, "rb") as f:
        data = f.read()

    counts = []
    for old, new in rules():
        n = data.count(old)
        counts.append((n, old[:32]))
        data = data.replace(old, new)

    remaining = data.count(b"OpenCode") + data.count("OpenCode".encode("utf-16-le"))
    found = sum(n for n, _ in counts)
    for n, label in counts:
        if n:
            print("  %4d x  %s" % (n, repr(label)))

    if check:
        print("Modo --check: nenhum arquivo foi modificado.")
        # 0 = já rebrandado; 1 = ainda há o que substituir.
        return 0 if found == 0 else 1

    if remaining:
        print("AVISO: ainda restam %d ocorrencias de OpenCode no binario." % remaining, file=sys.stderr)

    mode = os.stat(path).st_mode
    tmp = path + ".coded-tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.chmod(tmp, mode)
    os.replace(tmp, path)
    print("Rebrand aplicado em %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
