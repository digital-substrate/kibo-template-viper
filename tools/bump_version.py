#!/usr/bin/env python3
"""Move the template version stamped into every generated file, or check that
the tree agrees with itself.

The stamp is a generated SDK's only record of which template snapshot produced
it. Each target writes it once, in its `banner.stg`, which every template it
renders imports and calls; the runtime a target copies verbatim into every
generated package states it in each file's header. When a template renders
without a banner, a runtime file carries no stamp, or two stamps disagree, a
consumer holding generated code has no way to answer "is my SDK affected by
this fix, do I need to regenerate?" -- so all are failures here, not warnings.

    python tools/bump_version.py --check
    python tools/bump_version.py 1.2.3

Bumping the stamp is one half of a release; the CHANGELOG heading is the other,
and this script only warns about it.
"""

import argparse
import re
import sys
from pathlib import Path

TARGETS = ("cpp", "python", "typescript")

STAMP = re.compile(r"(Templates: kibo-template-viper )(\d+\.\d+\.\d+)( \(MIT\))")

# A target's runtime is copied verbatim into every generated package, not rendered, so
# it carries the stamp in its own header instead of calling the banner. It moves with
# the banners: a runtime left behind names a snapshot that did not produce it.
RUNTIME_DIR = "runtime"
RUNTIME_STAMP = re.compile(
    r"(The runtime of the kibo-template-viper )(\d+\.\d+\.\d+)( \w+ templates \(MIT\))")

# The Template Model revision this pack is written against — the accessors it reads
# from the generator. It is a declared dependency, not this repository's version: a
# pack ships a feature because its target gained something to project, and goes on
# needing the same model. One pack, one model, so the templates must agree.
MODEL = re.compile(r"Template Model (\d+)\.")

# The runtime a target is generated against, stamped beside the runtime it
# qualifies. The template version no longer carries it -- MAJOR.MINOR tracks the
# Template Model kibo exposes, not the runtime -- so the generated file has to
# say it itself, and the three targets do not agree on it.
RUNTIME = {
    "cpp": re.compile(r"the `viper` C\+\+ runtime (\S+),"),
    "python": re.compile(r"imports `dsviper` (\S+),"),
    "typescript": re.compile(r"imports `@digitalsubstrate/dsviper` (.+?),"),
}
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
RELEASED = re.compile(r"^## \[(\d+\.\d+\.\d+)\]", re.MULTILINE)

# A template calls its target's banner: `<banner(m)>`, or a variant for a file that is
# not code (`<manifest_banner(m)>`, `<configuration_banner(m)>`).
BANNER = "banner.stg"
CALLS = re.compile(r"<\w*banner\(")

# Templates whose generated output cannot carry a comment. The rest of the project
# generated alongside them carries the stamp, so the snapshot is still identifiable.
EXEMPT = {
    "typescript/package.json.stg": "npm parses package.json as strict JSON",
    "python/py.typed.stg": "an empty PEP 561 marker",
    "python/pool_common.stg": "definitions the pool templates import; it renders nothing itself",
}


def read(path):
    """Decode without newline translation, so Windows cannot smuggle in CRLF."""
    return path.read_bytes().decode("utf-8")


def write(path, text):
    path.write_bytes(text.encode("utf-8"))


def templates(root):
    found = []
    for target in TARGETS:
        found.extend(sorted((root / target).rglob("*.stg")))
    return found


def runtime_files(root):
    found = []
    for target in TARGETS:
        directory = root / target / RUNTIME_DIR
        if directory.is_dir():
            found.extend(sorted(p for p in directory.iterdir()
                                if p.is_file() and p.suffix in (".py", ".ts")))
    return found


def survey(root):
    """Return (stamped, versions, unstamped, runtimes, models) across the tree.

    `stamped` are the banners and the runtime files, which carry the stamp; `unstamped`
    are the templates that render without calling a banner, the runtime files without a
    stamp, and the targets that have no banner. `versions` maps each stamped version to
    the files that carry it."""
    stamped, versions, unstamped = [], {}, []
    runtimes = {target: set() for target in TARGETS}
    models = set()
    for target in TARGETS:
        if not (root / target / BANNER).exists():
            unstamped.append(f"{target}/{BANNER}")
    for path in templates(root):
        rel = path.relative_to(root).as_posix()
        text = read(path)
        if path.name != BANNER:
            if not CALLS.search(text) and rel not in EXEMPT:
                unstamped.append(rel)
            continue

        match = STAMP.search(text)
        if match:
            stamped.append(path)
            for m in STAMP.finditer(text):
                versions.setdefault(m.group(2), []).append(rel)
        else:
            unstamped.append(rel)

        target = rel.split("/", 1)[0]
        runtimes[target].update(m.group(1) for m in RUNTIME[target].finditer(text))
        models.update(m.group(1) for m in MODEL.finditer(text))
    for path in runtime_files(root):
        rel = path.relative_to(root).as_posix()
        found = [m.group(2) for m in RUNTIME_STAMP.finditer(read(path))]
        if found:
            stamped.append(path)
            for version in found:
                versions.setdefault(version, []).append(rel)
        else:
            unstamped.append(rel)
    return stamped, versions, unstamped, runtimes, models


def check(root, total, stamped, versions, unstamped, runtimes, models):
    """Report every invariant that is broken. Returns an exit code."""
    if not total:
        print("error: no templates found; is this the repository root?", file=sys.stderr)
        return 2

    failed = False
    if unstamped:
        print("error: template(s) rendering without the version stamp:", file=sys.stderr)
        for rel in unstamped:
            print("  " + rel, file=sys.stderr)
        print("Call the target's banner, or exempt the file in EXEMPT with a reason; a runtime"
              " file states the stamp in its header.", file=sys.stderr)
        failed = True

    if len(versions) > 1:
        print("error: templates disagree on the version:", file=sys.stderr)
        for version in sorted(versions):
            print("  {}: {}".format(version, ", ".join(sorted(set(versions[version])))),
                  file=sys.stderr)
        failed = True

    if len(models) > 1:
        print("error: templates disagree on the Template Model they need: "
              + ", ".join(sorted(models)), file=sys.stderr)
        failed = True

    for target, found in runtimes.items():
        if len(found) > 1:
            print(f"error: {target} templates disagree on the runtime they target: "
                  + ", ".join(sorted(found)), file=sys.stderr)
            failed = True

    return 1 if failed else 0


def changelog_warning(root, version):
    """The stamp should match the newest released CHANGELOG heading. Only a
    warning: a release moves the two in separate steps."""
    path = root / "CHANGELOG.md"
    if not path.exists():
        return
    headings = RELEASED.findall(read(path))
    if headings and headings[0] != version:
        print("warning: templates stamp {} but the newest CHANGELOG release is {}"
              .format(version, headings[0]), file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true",
                       help="report the stamped version and verify the tree")
    group.add_argument("version", nargs="?",
                       help="the new version to stamp, as X.Y.Z")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    total = templates(root)
    stamped, versions, unstamped, runtimes, models = survey(root)

    code = check(root, total, stamped, versions, unstamped, runtimes, models)
    if code:
        return code

    current = next(iter(versions))

    if args.check:
        banners = sum(1 for p in stamped if p.name == BANNER)
        print("{} ({} banners, {} templates calling them, {} exempt, {} runtime files)"
              .format(current, banners, len(total) - banners - len(EXEMPT), len(EXEMPT),
                      len(stamped) - banners))
        changelog_warning(root, current)
        return 0

    if not VERSION.match(args.version):
        print("error: version must be X.Y.Z, got '{}'".format(args.version), file=sys.stderr)
        return 2
    if args.version == current:
        print("already at " + current)
        return 0

    for path in stamped:
        pattern = STAMP if path.name == BANNER else RUNTIME_STAMP
        write(path, pattern.sub(r"\g<1>" + args.version + r"\g<3>", read(path)))

    after_stamped, after_versions, _, _, _ = survey(root)
    if set(after_versions) != {args.version} or len(after_stamped) != len(stamped):
        print("error: rewrite did not converge (found {}, {} of {} stamped)"
              .format(", ".join(sorted(after_versions)), len(after_stamped), len(stamped)),
              file=sys.stderr)
        return 1

    print("{} -> {} ({} files)".format(current, args.version, len(after_stamped)))
    print("Remember the CHANGELOG heading.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
