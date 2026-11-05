#!/usr/bin/env python3
"""Native WeKnora entry: query/read/edit/audit/review, no local document store."""

import argparse
import json
from pathlib import Path
import sys
from client import Client, KnowledgeError
from native import NativeStore
from read_set import read_set
from presentation import compact_result
from migration import migrate
from store_factory import configured_store


DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config/item-domain.json"


def main():
    p = argparse.ArgumentParser(description="WeKnora 原生业务知识")
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--source-root")
    cmds = p.add_subparsers(dest="command", required=True)
    q = cmds.add_parser("query")
    q.add_argument("question")
    q.add_argument("--term", action="append")
    q.add_argument("--capability")
    q.add_argument(
        "--intent",
        choices=[
            "matched",
            "source_required",
            "runtime_required",
            "ambiguous",
            "not_found",
        ],
    )
    q.add_argument("--detail", choices=["summary", "full"], default="summary")
    q.add_argument("--limit", type=int, default=5)
    r = cmds.add_parser("read")
    r.add_argument("slug")
    bundle = cmds.add_parser("read-set", help="按声明清单读取必要正文并核对输入变化")
    bundle.add_argument("sources", nargs="+")
    bundle.add_argument("--nav", action="append")
    bundle.add_argument("--max-pages", type=int, default=12)
    bundle.add_argument("--max-bytes", type=int, default=250000)
    for cmd in [q, r, bundle]:
        cmd.add_argument(
            "--task",
            choices=["general", "dev", "impact", "test", "troubleshoot", "current"],
            default="general",
        )
    cmds.add_parser("status")
    migration = cmds.add_parser("migrate-format")
    migration.add_argument("--manifest", required=True)
    migration.add_argument("--backup", required=True)
    migration.add_argument("--apply", action="store_true")
    a = cmds.add_parser("audit")
    a.add_argument("--slug")
    a.add_argument("--record", action="store_true")
    a.add_argument("--shared-baseline", action="store_true")
    for cmd in [q, r, bundle, a]:
        cmd.add_argument(
            "--view", choices=["compact", "diagnostic"], default="diagnostic"
        )
    for name in ["edit", "evidence", "review", "withdraw", "revert", "repair-record"]:
        c = cmds.add_parser(name)
        c.add_argument("slug")
        c.add_argument("--version", type=int, required=True)
        c.add_argument("--apply", action="store_true")
        if name == "edit":
            c.add_argument("--content", required=True)
        if name == "evidence":
            c.add_argument("--governance", required=True)
            c.add_argument(
                "--initialize",
                action="store_true",
                help="仅为没有业务身份的新页面初始化核验记录",
            )
        if name == "review":
            c.add_argument("--report", required=True)
        if name == "revert":
            c.add_argument("--target-version", type=int, required=True)
        if name in ["withdraw", "repair-record"]:
            c.add_argument(
                "--backup",
                help="写入前的精确页面ZIP；apply时必需，已有备份必须完全匹配",
            )
    args = p.parse_args()
    try:
        config = json.loads(Path(args.config).read_text())
        write = bool(getattr(args, "apply", False) or getattr(args, "record", False))
        store = configured_store(
            config, write=write, client_class=Client, store_class=NativeStore
        )
        if args.command == "migrate-format":
            result = migrate(
                store,
                json.loads(Path(args.manifest).read_text()),
                args.backup,
                args.apply,
            )
        elif args.command == "query":
            if not 1 <= args.limit <= 50:
                raise KnowledgeError("limit 应为 1–50")
            result = store.query(
                args.question,
                args.term,
                args.limit,
                args.detail,
                args.source_root,
                args.task,
                args.capability,
                args.intent,
            )
        elif args.command == "read":
            catalog = None
            if "/" not in args.slug and args.slug != "index":
                catalog = store.source_catalog()
            slug = store.resolve_source(args.slug, catalog)
            result = store.read(slug, args.source_root, args.task)
            if catalog and catalog[1]:
                result.update(
                    status="partial",
                    resolution_errors=catalog[1],
                    requires_source_check=True,
                )
        elif args.command == "read-set":
            result = read_set(
                store,
                args.sources,
                args.nav,
                args.source_root,
                args.task,
                args.max_pages,
                args.max_bytes,
            )
        elif args.command == "status":
            pages = store.pages()
            result = {
                "pages": len(pages),
                "kb_id": config["kb_id"],
                "source_of_truth": "native_weknora_wiki",
            }
        elif args.command == "audit":
            result = store.audit(
                args.source_root, args.record, args.shared_baseline, args.slug
            )
        elif args.command == "edit":
            result = store.update(
                args.slug, Path(args.content).read_text(), args.version, args.apply
            )
        elif args.command == "review":
            result = store.review(
                args.slug,
                json.loads(Path(args.report).read_text()),
                args.version,
                args.source_root,
                args.apply,
            )
        elif args.command == "evidence":
            result = store.evidence(
                args.slug,
                json.loads(Path(args.governance).read_text()),
                args.version,
                args.apply,
                args.initialize,
            )
        elif args.command == "withdraw":
            result = store.withdraw(args.slug, args.version, args.apply, args.backup)
        elif args.command == "repair-record":
            result = store.repair_record(
                args.slug, args.version, args.apply, args.backup, args.source_root
            )
        else:
            result = store.revert(
                args.slug, args.target_version, args.version, args.apply
            )
        if getattr(args, "view", "diagnostic") == "compact":
            result = compact_result(result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result.get("status") == "partial" else 0
    except (KnowledgeError, OSError, ValueError, KeyError, TypeError) as exc:
        msg = (
            str(exc)
            if isinstance(exc, KnowledgeError)
            else "配置、输入或远端治理协议无效"
        )
        print(
            json.dumps({"status": "error", "error": msg}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
