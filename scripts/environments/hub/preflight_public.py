"""The check to run right before each repo goes public: it changes nothing and prints pass or fail per item.

1. ``manifest``: ``competition/submission.yaml`` parses, has the template's keys and value types, every path it names
   exists at ``HEAD``, and every number of ``SUBMISSION.md`` is in it.
2. ``hub-files``: each Hub repo's files and hashes equal its committed manifest (on Modal, where the token is).
3. ``links``: every link in the writeup, the cards and the Space text points at a repo, branch or file that exists. The
   links of ``EXPECTED_BEFORE_PUBLIC_PUSH`` are listed apart until ``--after-public-push``, which requires them too.
4. ``dashes-hangul``: no en or em dash and no Hangul in those texts, ``SUBMISSION.md`` and ``submission.yaml``.
5. ``env-file``: no ``.env`` is tracked or was ever committed on ``origin/work``.
6. ``trufflehog-git`` and ``trufflehog-tree``: no verified secret in the history of ``origin/work`` or in the tree at
   ``HEAD``; unverified findings are listed for a reader to judge.
7. ``user-name`` and ``addresses``: the PC's user folder name and email addresses outside reserved test domains, in the
   tree and in the history of this branch's own commits; each hit is listed with its commit and file, masked. The hits
   CJ accepted are listed apart with their reasons and do not fail the item; any other hit does.

    MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 MSYS_NO_PATHCONV=1 modal run -m scripts.environments.hub.preflight_public \\
        --trufflehog <path to trufflehog 3.100.1> --out <report.json outside the repo>
"""

import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import modal
import yaml
from huggingface_hub import HfApi, hf_hub_download
from huggingface_hub.errors import EntryNotFoundError, RepositoryNotFoundError

from scripts.environments.hub.modal_hub_toolworlds import hub_image
from scripts.environments.inference.modal_toolworlds import hf_secret

BRANCH = "origin/work"
OWNER = "chanjoongx"
# Each Hub repo and where its expected files are recorded.
HUB_REPOS = {
    "toolworlds-qwen3-4b-lora": "model",
    "toolworlds-train": "dataset",
    "toolworlds-eval": "dataset",
    "toolworlds-evidence": "dataset",
    "toolworlds-trajectories": "dataset",
    "toolworlds-demo": "space",
}
# The record of the trajectory archive on the Hub: its bytes and sha256.
TRAJECTORIES_SUMMARY = "competition/runs/14-trajectories/summary.json"
CARDS = [f"competition/hub/{name}/README.md" for name in HUB_REPOS if name != "toolworlds-demo"]
SPACE_TEXT = ["competition/space/README.md", "competition/space/page.md", "competition/space/sources.md"]
WRITEUP = ["competition/writeup/WRITEUP.md", "competition/writeup/details.md", "competition/writeup/sources.md"]
TEXTS = [*WRITEUP, *CARDS, *SPACE_TEXT, "competition/SUBMISSION.md", "competition/submission.yaml"]
DASH = re.compile("[\u2013\u2014]")
HANGUL = re.compile("[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]")
URL = re.compile(r"https?://[^\s)<>\]\"'`|]+")
EMAIL = re.compile(
    r"(?<![\w.%+-])[A-Za-z0-9](?:[A-Za-z0-9._%+-]*[A-Za-z0-9])?@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![\w(])"
)
# What git grep pre-selects; EMAIL then reads the whole line, so a match is never cut at the grep's edge.
LOOSE_ADDRESS = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
RESERVED = ("example.com", "example.org", "example.net")
RESERVED_SUFFIXES = (".example", ".test", ".invalid", ".localhost")
LOOPBACK = ("127.0.0.1", "localhost", "0.0.0.0")
# Hits accepted on purpose, each with its reason; they are listed in the report but do not fail the check.
ACCEPTED_NAME_IN_HISTORY = {
    "d2c5a91fc2fb competition/runs/05-adapter-dev-s0-20261203T032238Z/modal_run.log": (
        "the blob this commit added; report 12 replaced the name (commit 652ab624), and CJ chose on 2026-12-08 to keep "
        "the old blob rather than rewrite the history (report 13c)"
    ),
}
ACCEPTED_ADDRESSES = {
    "noreply@anthropic.com": "the Co-Authored-By trailer the session rules put on every commit",
}
# Accepted only as a commit's author or committer, never in a patch, a message or the tree. Keyed by the first 16 hex
# characters of the SHA-256 of the lowercased address, so the address itself is not written here.
ACCEPTED_IDENTITIES = {
    "5b2027f89c0eeeb8": (
        "CJ's address, the author and committer of every commit of the branch; CJ chose on 2026-12-08 to keep it "
        "rather than rewrite the history (report 13c)"
    ),
}

# Links that resolve only after the final code is pushed to the public fork: before that push they are listed and do
# not fail the check; with --after-public-push each must resolve.
EXPECTED_BEFORE_PUBLIC_PUSH = {
    "https://github.com/chanjoongx/halo/tree/work": "the branch work reaches the public fork with the final push",
    "https://github.com/chanjoongx/halo/blob/work/competition/PREREGISTRATION.md": "the same push",
}

app = modal.App("toolworlds-preflight")


def _git(*args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and done.returncode:
        raise SystemExit(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


@app.function(image=hub_image, secrets=[hf_secret], cpu=2, memory=4096, timeout=1800)
def hub_report(expected: dict[str, dict], links: list[str]) -> dict:
    """Read-only: each repo's files against ``expected`` (repo id to type and {path: [bytes, sha256]}), and whether
    each Hub link resolves, with the token and without it."""
    api = HfApi()
    repos = {}
    for repo_id, spec in expected.items():
        try:
            info = api.repo_info(repo_id, repo_type=spec["type"], files_metadata=True)
        except RepositoryNotFoundError:
            repos[repo_id] = {"exists": False}
            continue
        found, problems = {}, []
        for sibling in info.siblings:
            if sibling.rfilename == ".gitattributes":
                continue
            if sibling.lfs:
                found[sibling.rfilename] = [sibling.size, sibling.lfs.sha256]
            else:
                path = hf_hub_download(repo_id, sibling.rfilename, repo_type=spec["type"], revision=info.sha)
                found[sibling.rfilename] = [os.path.getsize(path), _sha256(path)]
        for path in sorted(set(spec["files"]) | set(found)):
            if path not in found:
                problems.append(f"missing on the Hub: {path}")
            elif path not in spec["files"]:
                problems.append(f"not in the manifest: {path}")
            elif found[path] != spec["files"][path]:
                problems.append(f"differs: {path} (Hub {found[path][0]} bytes, manifest {spec['files'][path][0]})")
        repos[repo_id] = {
            "exists": True,
            "private": info.private,
            "sha": info.sha,
            "files": len(found),
            "problems": problems,
        }
    checked = {}
    for link in links:
        match = re.match(
            r"https://huggingface\.co/(datasets/|spaces/)?([^/]+/[^/#?]+)(?:/(blob|resolve|tree)/([^/]+)/(.+))?", link
        )
        if not match:
            checked[link] = {"ok": False, "why": "not a repo link"}
            continue
        kind = {"datasets/": "dataset", "spaces/": "space"}.get(match.group(1) or "", "model")
        repo_id, revision, path = match.group(2), match.group(4), match.group(5)
        anonymous = urllib.request.Request(f"https://huggingface.co/api/{kind}s/{repo_id}", method="GET")
        try:
            with urllib.request.urlopen(anonymous, timeout=30) as reply:
                public = reply.status == 200
        except urllib.error.HTTPError:
            public = False
        try:
            api.repo_info(repo_id, repo_type=kind)
            if path is None:
                ok = True
            elif match.group(3) == "tree":
                ok = any(api.list_repo_tree(repo_id, path_in_repo=path, repo_type=kind, revision=revision))
            else:
                ok = api.file_exists(repo_id, path.split("#")[0], repo_type=kind, revision=revision)
            checked[link] = {"ok": bool(ok), "public": public, "why": "" if ok else "no such file"}
        except (RepositoryNotFoundError, EntryNotFoundError):
            checked[link] = {"ok": False, "public": public, "why": "no such repo"}
    return {"repos": repos, "links": checked}


def _template() -> dict:
    _git("fetch", "--quiet", "halo", "competition")
    return yaml.safe_load(_git("show", "FETCH_HEAD:competition/submission.yaml"))


def _walk(ours, template, path: str = "") -> list[str]:
    problems = []
    if path == ".extra":
        return [f".extra.{key} is not a quoted string" for key, value in ours.items() if not isinstance(value, str)]
    if isinstance(template, dict):
        if not isinstance(ours, dict):
            return [f"{path}: not a mapping"]
        if set(ours) != set(template):
            problems.append(
                f"{path}: keys differ: extra {sorted(set(ours) - set(template))}, missing {sorted(set(template) - set(ours))}"
            )
        for key in set(ours) & set(template):
            problems += _walk(ours[key], template[key], f"{path}.{key}")
    elif template is None:
        if ours is not None and not isinstance(ours, (int, float)):
            problems.append(f"{path}: {type(ours).__name__} where the template has an empty number")
    elif type(ours) is not type(template) and not all(isinstance(v, (int, float)) for v in (ours, template)):
        problems.append(f"{path}: {type(ours).__name__} where the template has {type(template).__name__}")
    return problems


def _named_paths(manifest: dict) -> list[str]:
    """The repo paths the manifest's fields name: files, folders and the modules and scripts of its commands."""
    paths = []
    run, finetune = manifest.get("run", {}), manifest.get("finetune", {})
    paths += [v for v in (run.get("config"), finetune.get("recipe")) if v]
    paths += [p.strip() for p in (finetune.get("dataset_code") or "").split(",") if p.strip()]
    for value in [*manifest.get("artifacts", []), *manifest.get("trajectories", [])]:
        if not value.startswith("http"):
            paths.append(value)
    for command in (run.get("command"), finetune.get("command"), finetune.get("eval_command")):
        for module in re.findall(r"-m\s+([\w.]+)", command or ""):
            paths.append(module.replace(".", "/") + ".py")
        paths += re.findall(
            r"(?<![\w/$])((?:competition|scripts|toolworlds)/[\w./-]+\.(?:py|sh|yaml|json))", command or ""
        )
    return sorted(set(paths))


def check_manifest() -> dict:
    sys.path.insert(0, "competition/writeup")
    from make_figures import _norm, numbers  # noqa: PLC0415  the writeup's number reader, a script folder, local only

    text = _git("show", "HEAD:competition/submission.yaml")
    manifest = yaml.safe_load(text)
    problems = _walk(manifest, _template())
    for path in _named_paths(manifest):
        if subprocess.run(["git", "cat-file", "-e", f"HEAD:{path.rstrip('/')}"], capture_output=True).returncode:
            problems.append(f"names a path missing at HEAD: {path}")
    held = {_norm(t) for t in numbers(text)}
    summary = _git("show", "HEAD:competition/SUBMISSION.md")
    problems += [f"SUBMISSION.md number not in the manifest: {t}" for t in numbers(summary) if _norm(t) not in held]
    return {"ok": not problems, "paths_checked": len(_named_paths(manifest)), "problems": problems}


def _expected_hub() -> dict[str, dict]:
    expected = {}
    for name, kind in HUB_REPOS.items():
        folder = f"competition/hub/{name}"
        if name == "toolworlds-trajectories":
            summary = json.loads(_git("show", f"HEAD:{TRAJECTORIES_SUMMARY}"))["archive"]
            card = _git("show", f"HEAD:{folder}/README.md").encode("utf-8")
            files = {
                "trajectories.tar.gz": [summary["bytes"], summary["sha256"]],
                "README.md": [len(card), hashlib.sha256(card).hexdigest()],
            }
        else:
            spec = json.loads(_git("show", f"HEAD:{folder}/manifest.json"))
            files = {path: [entry["bytes"], entry["sha256"]] for path, entry in spec["files"].items()}
        expected[f"{OWNER}/{name}"] = {"type": kind, "files": files}
    return expected


# Hub pages that are not repos: checked as plain web pages.
HUB_SITE = ("docs", "blog", "papers", "pricing", "join", "learn", "settings", "api")


def _hub_repo_link(url: str) -> bool:
    parts = url.split("/")
    return url.startswith("https://huggingface.co/") and len(parts) > 4 and parts[3] not in HUB_SITE


def _links() -> list[str]:
    """Every web link in the public text; a loopback address (a server URL in a command) is not a link."""
    found = []
    for path in [*WRITEUP, *CARDS, *SPACE_TEXT]:
        for url in URL.findall(_git("show", f"HEAD:{path}")):
            if urllib.parse.urlsplit(url).hostname not in LOOPBACK:
                found.append(url.rstrip(".,;:"))
    return sorted(set(found))


def _http_status(url: str) -> int:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            return reply.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, OSError):
        return 0


def check_other_links(links: list[str]) -> dict:
    """GitHub links through ``gh api`` (repo, and the file or folder at its ref); the rest by an HTTP GET."""
    results = {}
    for link in links:
        if _hub_repo_link(link):
            continue
        match = re.match(r"https://github\.com/([^/]+/[^/#?]+)(?:/(?:blob|tree)/([^/#?]+)(?:/([^#?]+))?)?", link)
        if match:
            repo, ref, path = match.groups()
            if ref is None:
                api_path = f"repos/{repo}"
            elif path is None:
                api_path = f"repos/{repo}/branches/{ref}"
            else:
                api_path = f"repos/{repo}/contents/{path}?ref={ref}"
            done = subprocess.run(["gh", "api", api_path, "--silent"], capture_output=True, text=True)
            results[link] = {
                "ok": done.returncode == 0,
                "why": "" if done.returncode == 0 else done.stderr.strip()[:120],
            }
        else:
            status = _http_status(link)
            blocked = status in (401, 403, 429)
            results[link] = {
                "ok": 200 <= status < 400 or blocked,
                "status": status,
                "why": "refuses automated reading" if blocked else "",
            }
    return results


def check_texts() -> dict:
    counts = {}
    for path in TEXTS:
        text = _git("show", f"HEAD:{path}")
        counts[path] = [len(DASH.findall(text)), len(HANGUL.findall(text))]
    bad = {path: c for path, c in counts.items() if any(c)}
    return {
        "ok": not bad,
        "files": len(counts),
        "problems": [f"{p}: {c[0]} dashes, {c[1]} Hangul" for p, c in bad.items()],
    }


def check_env_file() -> dict:
    tracked = [p for p in _git("ls-files").splitlines() if p == ".env" or p.endswith("/.env")]
    ever = sorted(
        {
            line.split(" ", 1)[1]
            for line in _git("rev-list", "--objects", BRANCH).splitlines()
            if " " in line and (line.endswith(" .env") or line.endswith("/.env"))
        }
    )
    return {"ok": not tracked and not ever, "tracked": tracked, "in_history": ever}


def _trufflehog(binary: str, *args: str) -> tuple[dict, list[dict]]:
    """trufflehog's own summary (chunks, bytes and the two counts; empty when the scan did not finish) and each
    finding, its raw value cut to four characters."""
    done = subprocess.run(
        [binary, *args, "--json", "--no-update"], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    summary = {}
    for line in done.stderr.splitlines():
        if '"finished scanning"' in line and not done.returncode:
            entry = json.loads(line)
            summary = {key: entry[key] for key in ("chunks", "bytes", "verified_secrets", "unverified_secrets")}
    findings = []
    for line in done.stdout.splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "DetectorName" not in item:
            continue
        data = item.get("SourceMetadata", {}).get("Data", {})
        where = data.get("Git") or data.get("Filesystem") or {}
        raw = item.get("Raw") or ""
        findings.append(
            {
                "detector": item["DetectorName"],
                "verified": item.get("Verified", False),
                "commit": (where.get("commit") or "")[:12],
                "file": where.get("file", ""),
                "line": where.get("line"),
                "shape": f"{raw[:4]}... ({len(raw)} characters)",
            }
        )
    return summary, findings


def check_trufflehog(binary: str) -> dict:
    # file:// and the path as written: trufflehog 3.100.1 doubles the drive letter of a file:/// URI on Windows.
    git_summary, history = _trufflehog(
        binary, "git", "file://" + pathlib.Path.cwd().as_posix(), f"--branch={BRANCH.split('/', 1)[1]}"
    )
    with tempfile.TemporaryDirectory() as tree:
        archive = os.path.join(tree, "head.tar")
        subprocess.run(["git", "archive", "--format=tar", "-o", archive, "HEAD"], check=True)
        with tarfile.open(archive) as handle:
            handle.extractall(os.path.join(tree, "head"), filter="data")
        os.remove(archive)
        tree_summary, files = _trufflehog(binary, "filesystem", os.path.join(tree, "head"))
        for item in files:
            item["file"] = os.path.relpath(item["file"], os.path.join(tree, "head")) if item["file"] else ""
    return {
        "git": {
            "ok": bool(git_summary) and not any(f["verified"] for f in history),
            "scan": git_summary,
            "verified": sum(f["verified"] for f in history),
            "unverified": [f for f in history if not f["verified"]],
        },
        "tree": {
            "ok": bool(tree_summary) and not any(f["verified"] for f in files),
            "scan": tree_summary,
            "verified": sum(f["verified"] for f in files),
            "unverified": [f for f in files if not f["verified"]],
        },
    }


def _mask(address: str) -> str:
    local, _, domain = address.partition("@")
    return f"{local[0]}***@{domain}"


def _digest(address: str) -> str:
    return hashlib.sha256(address.lower().encode("utf-8")).hexdigest()[:16]


def _reserved(domain: str) -> bool:
    domain = domain.lower()
    return domain in RESERVED or domain == "localhost" or domain.endswith(RESERVED_SUFFIXES)


def check_name_and_addresses(user_name: str, base: str) -> dict:
    """The user folder name and the addresses outside reserved domains: in the tree at HEAD (an address also in the
    base commit's tree is Halo's own and listed apart), and in this branch's own commits (patches, messages, author and
    committer)."""
    name = re.compile(re.escape(user_name), re.I)
    tree_name = [
        line.split(":")[1]
        for line in _git("grep", "--text", "-i", "-c", "-F", user_name, "HEAD", check=False).splitlines()
    ]
    base_addresses = {
        m.group(0).lower() for m in EMAIL.finditer(_git("grep", "-h", "-I", "-E", LOOSE_ADDRESS, base, check=False))
    }
    tree_addresses, upstream = {}, set()
    for line in _git("grep", "-I", "-n", "-E", LOOSE_ADDRESS, "HEAD", check=False).splitlines():
        _, path, number, found = line.split(":", 3)
        for match in EMAIL.finditer(found):
            if _reserved(match.group(1)) or match.group(0).lower() in ACCEPTED_ADDRESSES:
                continue
            if match.group(0).lower() in base_addresses:
                upstream.add(match.group(0).lower())
                continue
            tree_addresses.setdefault(_mask(match.group(0)), []).append(f"{path}:{number}")
    history_name, history_addresses, accepted, identities = [], {}, {}, {}
    log = _git(
        "log",
        "-p",
        "--text",
        "--no-color",
        "--format=COMMIT %H%nAUTHOR %an <%ae>%nCOMMITTER %cn <%ce>%n%B",
        f"{base}..{BRANCH}",
    )
    commit, path = "", ""
    for line in log.splitlines():
        if line.startswith("COMMIT "):
            commit, path = line[7:19], ""
            continue
        if line.startswith("+++ b/"):
            path = line[6:]
            continue
        if line.startswith(("-", "--- ")):
            continue
        where = f"{commit} {path or '(message or author)'}"
        if name.search(line):
            history_name.append(where)
        for match in EMAIL.finditer(line):
            if match.group(0).lower() in ACCEPTED_ADDRESSES:
                accepted.setdefault(match.group(0).lower(), set()).add(commit)
            elif line.startswith(("AUTHOR ", "COMMITTER ")) and _digest(match.group(0)) in ACCEPTED_IDENTITIES:
                identities.setdefault((_mask(match.group(0)), _digest(match.group(0))), set()).add(commit)
            elif not _reserved(match.group(1)):
                kind = (
                    "author/committer"
                    if line.startswith(("AUTHOR ", "COMMITTER "))
                    else "patch"
                    if path
                    else "message"
                )
                history_addresses.setdefault(f"{_mask(match.group(0))} ({kind})", set()).add(commit)
    return {
        "user_name": {
            "tree": tree_name,
            "history": sorted(set(history_name) - set(ACCEPTED_NAME_IN_HISTORY)),
            "accepted": {
                place: ACCEPTED_NAME_IN_HISTORY[place]
                for place in sorted(set(history_name) & set(ACCEPTED_NAME_IN_HISTORY))
            },
        },
        "addresses": {
            "tree": tree_addresses,
            "history": {k: {"commits": len(v), "first": sorted(v)[:3]} for k, v in history_addresses.items()},
            "accepted": {
                **{k: {"commits": len(v), "why": ACCEPTED_ADDRESSES[k]} for k, v in accepted.items()},
                **{
                    f"{masked} (author/committer)": {"commits": len(v), "why": ACCEPTED_IDENTITIES[digest]}
                    for (masked, digest), v in identities.items()
                },
            },
            "upstream_in_tree": len(upstream),
        },
    }


@app.local_entrypoint()
def main(trufflehog: str, out: str, user_name: str = "", after_public_push: bool = False) -> None:
    user_name = user_name or os.path.basename(os.environ.get("USERPROFILE") or os.environ["HOME"])
    base = re.search(r'^base_commit: "([0-9a-f]{40})"$', _git("show", "HEAD:competition/submission.yaml"), re.M).group(
        1
    )
    report = {
        "head": _git("rev-parse", "HEAD").strip(),
        "branch": _git("rev-parse", BRANCH).strip(),
        "when_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
    }
    report["manifest"] = check_manifest()
    links = _links()
    hub = hub_report.remote(_expected_hub(), [u for u in links if _hub_repo_link(u)])
    report["hub_files"] = {
        "ok": all(r.get("exists") and not r["problems"] for r in hub["repos"].values()),
        "repos": hub["repos"],
    }
    other = check_other_links(links)
    every = {**hub["links"], **other}
    waived = {} if after_public_push else EXPECTED_BEFORE_PUBLIC_PUSH
    failing = {k: v for k, v in every.items() if not v["ok"]}
    report["links"] = {
        "ok": all(k in waived for k in failing)
        and (not after_public_push or EXPECTED_BEFORE_PUBLIC_PUSH.keys() <= every.keys()),
        "count": len(every),
        "failing": {k: v for k, v in failing.items() if k not in waived},
        "expected_failing": {k: {**v, "why_expected": waived[k]} for k, v in failing.items() if k in waived},
        "after_public_push": after_public_push,
        "all": every,
    }
    report["dashes_hangul"] = check_texts()
    report["env_file"] = check_env_file()
    report["trufflehog"] = check_trufflehog(trufflehog)
    found = check_name_and_addresses(user_name, base)
    report["user_name"] = found["user_name"]
    report["addresses"] = found["addresses"]
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False, default=sorted)
    rows = [
        (
            "manifest",
            report["manifest"]["ok"],
            f"{len(report['manifest']['problems'])} problems, {report['manifest']['paths_checked']} paths",
        ),
        (
            "hub-files",
            report["hub_files"]["ok"],
            "; ".join(
                f"{k.split('/')[1]}: {'private' if v.get('private') else 'public'}, {len(v.get('problems', []))} problems"
                for k, v in hub["repos"].items()
            ),
        ),
        (
            "links",
            report["links"]["ok"],
            f"{len(report['links']['failing'])} failing of {report['links']['count']}, "
            f"{len(report['links']['expected_failing'])} expected to fail before the public push"
            + (" (after-public-push: none waived)" if after_public_push else ""),
        ),
        (
            "dashes-hangul",
            report["dashes_hangul"]["ok"],
            f"{len(report['dashes_hangul']['problems'])} files with either, of {report['dashes_hangul']['files']}",
        ),
        (
            "env-file",
            report["env_file"]["ok"],
            f"tracked {report['env_file']['tracked']}, in history {report['env_file']['in_history']}",
        ),
        (
            "trufflehog-git",
            report["trufflehog"]["git"]["ok"],
            f"verified {report['trufflehog']['git']['verified']}, unverified {len(report['trufflehog']['git']['unverified'])}",
        ),
        (
            "trufflehog-tree",
            report["trufflehog"]["tree"]["ok"],
            f"verified {report['trufflehog']['tree']['verified']}, unverified {len(report['trufflehog']['tree']['unverified'])}",
        ),
        (
            "user-name",
            not found["user_name"]["tree"] and not found["user_name"]["history"],
            f"tree {len(found['user_name']['tree'])} files, history {len(found['user_name']['history'])} places, "
            f"accepted {len(found['user_name']['accepted'])}",
        ),
        (
            "addresses",
            not found["addresses"]["tree"] and not found["addresses"]["history"],
            f"tree {len(found['addresses']['tree'])}, history {len(found['addresses']['history'])}, "
            f"accepted {len(found['addresses']['accepted'])} (masked, in the report)",
        ),
    ]
    print(f"preflight at {report['head'][:12]} ({BRANCH} {report['branch'][:12]})")
    for item, ok, note in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {item:16} {note}")
    print(f"details: {out}")
