#!/usr/bin/env python3
"""Fixed checks for every contribution (runs in GitHub Actions, standard library only).

Errors (fail the check):
  - phone numbers, emails or secrets (API keys, tokens, private keys) in any text file;
  - a .md without its frontmatter (titulo, tipo, estado, actualizado, resumen) or with invalid values;
  - two documents with the same Johnny.Decimal code (e.g. two "22.01-..."); docs with
    estado: superado are left out, so an old URL can keep a page that links to the new one;
  - relative links that point to a file that does not exist.
Warnings (shown in the run, do not fail): external links that do not open, the same external link in
two documents.

Usage: python3 .github/scripts/revisar.py [--sin-red]
"""
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXT_EXT = {".md", ".yml", ".yaml", ".txt", ".json", ".csv"}
SKIP_DIRS = {".git", "node_modules"}
SELF = Path(__file__).resolve()

# Files that do not need frontmatter: root docs and the weekly summaries Hermes pushes.
NO_FRONTMATTER = {"README.md", "CONTRIBUTING.md"}
NO_FRONTMATTER_DIRS = ("50-59-comunidad/51-resumenes-semanales/", ".github/")

TIPOS = {"guia", "indice", "registro", "charla", "recurso"}
ESTADOS = {"vigente", "borrador", "superado"}
CAMPOS = ("titulo", "tipo", "estado", "actualizado", "resumen")

URL = re.compile(r"https?://[^\s)>\]\"'|]+")
PHONE = re.compile(r"(?<![\w/.])\+?\d[\d\s().-]{7,}\d(?![\w/])")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-zA-Z]{2,}")
DATE_LIKE = re.compile(r"^\d{4}-\d{2}-\d{2}$|^\d{1,2}/\d{1,2}/\d{2,4}$")
SECRETS = [
    ("clave de Anthropic", re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}")),
    ("clave de OpenAI", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{20,}")),
    ("token de GitHub", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("clave de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("clave de Google", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("token de Slack", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("clave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
JD_CODE = re.compile(r"^(\d{2}\.\d{2})[-.]")

errors, warnings = [], []


def rel(p):
    return p.relative_to(ROOT).as_posix()


def error(path, line, msg):
    errors.append((path, line, msg))


def warn(path, line, msg):
    warnings.append((path, line, msg))


def files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if p.suffix.lower() in TEXT_EXT and p.resolve() != SELF:
                yield p


def check_private_data(path, text):
    for n, line in enumerate(text.splitlines(), 1):
        clean = URL.sub(" ", line)  # long numbers inside links are ids, not phones
        for m in PHONE.finditer(clean):
            raw = m.group(0).strip()
            digits = re.sub(r"\D", "", raw)
            if len(digits) >= 9 and not DATE_LIKE.match(raw):
                error(path, n, f"parece un número de teléfono ({raw[:4]}…). No van teléfonos.")
        for m in EMAIL.finditer(clean):
            error(path, n, "parece un correo. No van correos.")
        for label, rx in SECRETS:
            if rx.search(line):
                error(path, n, f"parece una {label}. Nunca se suben claves ni tokens.")


def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    data = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([a-z_]+):\s*(.*?)\s*(?:#.*)?$", line)
        if m:
            data[m.group(1)] = m.group(2).strip().strip("'\"")
    return data


def check_frontmatter(path, text):
    r = rel(path)
    if r in NO_FRONTMATTER or r.startswith(NO_FRONTMATTER_DIRS):
        return
    fm = frontmatter(text)
    if fm is None:
        error(path, 1, "falta el bloque de datos al inicio (ver CONTRIBUTING.md).")
        return
    for campo in CAMPOS:
        if not fm.get(campo):
            error(path, 1, f"falta el dato '{campo}' en el bloque inicial.")
    if fm.get("tipo") and fm["tipo"] not in TIPOS:
        error(path, 1, f"tipo '{fm['tipo']}' no válido; usa uno de: {', '.join(sorted(TIPOS))}.")
    if fm.get("estado") and fm["estado"] not in ESTADOS:
        error(path, 1, f"estado '{fm['estado']}' no válido; usa uno de: {', '.join(sorted(ESTADOS))}.")
    if fm.get("actualizado") and not re.match(r"^\d{4}-\d{2}-\d{2}$", fm["actualizado"]):
        error(path, 1, "'actualizado' tiene que ser una fecha AAAA-MM-DD.")


def check_relative_links(path, text):
    for n, line in enumerate(text.splitlines(), 1):
        for target in MD_LINK.findall(line):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            target = target.split("#", 1)[0]
            if target and not (path.parent / target).exists():
                error(path, n, f"el enlace '{target}' apunta a algo que no existe.")


def check_external_links(seen):
    for url, places in sorted(seen.items()):
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0 (link check)"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = resp.status
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception as e:  # noqa: BLE001
            path, n = places[0]
            warn(path, n, f"no se pudo abrir {url} ({type(e).__name__}).")
            continue
        if status in (404, 410):
            path, n = places[0]
            warn(path, n, f"{url} responde {status} (no existe).")


def main():
    network = "--sin-red" not in sys.argv
    urls = {}
    codes = {}
    for path in sorted(files()):
        text = path.read_text(encoding="utf-8", errors="replace")
        check_private_data(path, text)
        if path.suffix == ".md":
            check_frontmatter(path, text)
            check_relative_links(path, text)
            r = rel(path)
            if not r.startswith(NO_FRONTMATTER_DIRS) and r not in NO_FRONTMATTER:
                m = JD_CODE.match(path.name)
                # A superseded doc may keep its old code (e.g. a "this guide moved" page at the old URL).
                if m and (frontmatter(text) or {}).get("estado") != "superado":
                    codes.setdefault(m.group(1), []).append(r)
                for n, line in enumerate(text.splitlines(), 1):
                    for url in URL.findall(line):
                        urls.setdefault(url.rstrip(".,;"), []).append((path, n))
    for code, paths in codes.items():
        if len(paths) > 1:
            for p in paths:
                error(ROOT / p, 1, f"el código {code} está repetido en: {', '.join(paths)}.")
    for url, places in urls.items():
        files_with = sorted({rel(p) for p, _ in places})
        if len(files_with) > 1:
            warn(places[0][0], places[0][1], f"{url} ya aparece en: {', '.join(files_with)}.")
    if network:
        check_external_links(urls)

    gha = os.environ.get("GITHUB_ACTIONS") == "true"
    for kind, items in (("warning", warnings), ("error", errors)):
        for path, line, msg in items:
            if gha:
                print(f"::{kind} file={rel(path)},line={line}::{msg}")
            else:
                print(f"{kind.upper()}: {rel(path)}:{line}: {msg}")
    print(f"\n{len(errors)} error(es), {len(warnings)} aviso(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
