"""Regenerate the schema bundles for working-draft Registry models."""

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FORMATS = {
    "json-schema": "document-schema.json",
    "json-structure": "document-schema.struct.json",
    "avro-schema": "document-schema.avsc",
    "openapi": "openapi.json",
}
DOMAIN_NAMES = {"openusd": "OpenUsd", "wot": "WoT"}


def generate(model):
    profile = model.stem.removeprefix("model").removeprefix("-")
    output_dir = model.parent / "schemas" / profile
    domain = model.parent.name
    if domain == "registry" and not profile:
        name = "RegistryOfRegistriesDocument"
    else:
        model_name = DOMAIN_NAMES.get(domain, title_case(domain))
        name = f"{model_name}{title_case(profile)}RegistryDocument"

    output_dir.mkdir(parents=True, exist_ok=True)
    for kind, filename in FORMATS.items():
        output = output_dir / filename
        args = []
        if kind in {"json-schema", "json-structure"}:
            args.extend(["--schema-id", f"https://xregistry.io/{output.relative_to(ROOT).as_posix()}"])
        if kind == "json-structure":
            args.extend(["--schema-name", name])
        subprocess.run(
            [sys.executable, str(ROOT / "tools" / "schema-generator.py"),
             "--type", kind, "--output", str(output), *args, str(model)],
            cwd=ROOT, check=True,
        )


def title_case(name):
    return "".join(part.capitalize() for part in re.findall(r"[a-zA-Z0-9]+", name))


if __name__ == "__main__":
    for path in sorted((ROOT / "workingdrafts").rglob("model*.json")):
        if path.name == "model.json" or re.fullmatch(r"model-[a-zA-Z0-9-]+\.json", path.name):
            generate(path)
