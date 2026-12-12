"""Generate the shared EN/KO reference from the actual runtime, and validate examples."""
from pathlib import Path
import argparse
import json
import re
import sys

GITDOC = Path(__file__).resolve().parents[1]
ROOT = GITDOC.parent
DOCS = GITDOC / "src" / "content" / "docs"
sys.path.insert(0, str(ROOT / "src"))

from guiderails.config import CONFIG_SCHEMA, DEFAULTS, RuntimeConfig, MAX_CONFIG_BYTES
from guiderails.engine import RuleEngine
from guiderails.rules import load_yaml

MISSING = object()

def display(value):
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))

def constraints(schema, defs=None):
    parts = []
    if "$ref" in schema:
        name = schema["$ref"].split("/")[-1]
        parts.append(name)
        if defs and name in defs:
            details = constraints(defs[name], None)
            if details:
                parts.append(details)
    if "type" in schema:
        parts.append(schema["type"])
    if "enum" in schema:
        parts.append(" | ".join(display(v) for v in schema["enum"]))
    if "const" in schema:
        parts.append("= " + display(schema["const"]))
    for key in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
                "minLength", "maxLength", "minItems", "maxItems", "uniqueItems", "pattern"):
        if key in schema:
            parts.append(f"{key}: {display(schema[key])}")
    if "items" in schema:
        parts.append("items: " + constraints(schema["items"], defs))
    if "oneOf" in schema:
        parts.append("oneOf: " + " | ".join(
            display(option.get("properties", {}).get("type", {}).get("const"))
            for option in schema["oneOf"]))
    return "; ".join(parts) or "custom / see description"

def rows(schema, defaults=None, prefix="", flatten=False, defs=None):
    defaults = {} if defaults is None else defaults
    result = []
    for key, spec in schema.get("properties", {}).items():
        path = prefix + key
        default = defaults.get(key, spec.get("default", MISSING))
        if flatten and spec.get("properties"):
            result.extend(rows(spec, default if isinstance(default, dict) else {},
                               prefix=path + ".", flatten=True, defs=defs))
            continue
        result.append({
            "key": path,
            "required": key in schema.get("required", []),
            "default": None if default is MISSING else display(default),
            "constraints": constraints(spec, defs),
        })
    return result

def verified_output_environment():
    data = json.loads((ROOT / "docs/verified-output-environment.json").read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or set(data) != {"hermes_sha", "python_version"}
            or not isinstance(data["hermes_sha"], str)
            or not re.fullmatch(r"[0-9a-f]{40}", data["hermes_sha"])
            or not isinstance(data["python_version"], str)
            or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", data["python_version"])):
        raise SystemExit("Invalid verified output environment: expected a full Hermes SHA and Python X.Y.Z")
    return data

def generate():
    rule_schema = json.loads((ROOT / "src/guiderails/schemas/pattern-set.v1.schema.json").read_text(encoding="utf-8"))
    defs = rule_schema["$defs"]
    rule = defs["rule"]
    matcher = {option["properties"]["type"]["const"]: option
               for option in rule["properties"]["matcher"]["oneOf"]}
    return {
        "verifiedOutputEnvironment": verified_output_environment(),
        "config": rows(CONFIG_SCHEMA, DEFAULTS, flatten=True),
        "configMaxBytes": MAX_CONFIG_BYTES,
        "document": rows(rule_schema),
        "rule": rows(rule),
        "match": rows(matcher["match"]),
        "regex": rows(matcher["regex"]),
        "selector": rows(defs["argumentSelector"]),
        "announce": rows(rule["properties"]["announce"]),
        "tests": rows(rule["properties"]["tests"], defs=defs),
    }

def check_docs():
    def pages(directory):
        result = {}
        for p in directory.iterdir():
            if p.suffix in (".md", ".mdx"):
                if p.stem in result:
                    raise SystemExit(f"Duplicate slug: {p}")
                result[p.stem] = p
        return result
    en, ko = pages(DOCS), pages(DOCS / "ko")
    if en.keys() != ko.keys():
        raise SystemExit(f"EN/KO mismatch: {sorted(en.keys() ^ ko.keys())}")
    count = 0
    for path in [*en.values(), *ko.values()]:
        text = path.read_text(encoding="utf-8")
        if "description:" not in text.split("---", 2)[1]:
            raise SystemExit(f"Missing description: {path}")
        if "hermes-guide-rails" in text:
            raise SystemExit(f"Old repository name: {path}")
        for example in re.findall(r"^ *~~~yaml[ \t]*\n(.*?)^ *~~~[ \t]*$|^ *\x60\x60\x60yaml[ \t]*\n(.*?)^ *\x60\x60\x60[ \t]*$", text, re.M | re.S):
            value = next(part for part in example if part)
            data = load_yaml(value)
            if not isinstance(data, dict) or "schema_version" not in data:
                continue
            try:
                if "rules" in data:
                    RuleEngine.from_yaml(value)
                else:
                    RuntimeConfig.from_yaml(value)
            except Exception as exc:
                raise SystemExit(f"Invalid YAML example in {path}: {exc}") from exc
            count += 1
    print(f"Checked {len(en)} EN/KO page pairs and {count} runtime YAML examples.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate source docs without writing generated data")
    args = parser.parse_args()
    check_docs()
    data = generate()
    if not args.check:
        target = GITDOC / "src/generated/reference.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Generated {target.relative_to(GITDOC)}")

if __name__ == "__main__":
    main()
