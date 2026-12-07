"""Approved SPEC02 maintenance CLI. Secrets never enter arguments or output."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api/src"))

from push_kids.data_management.catalog_reset import CatalogReset  # noqa: E402
from push_kids.knowledge.catalog_receipt import get_receipt  # noqa: E402
from push_kids.persistence.models import Child  # noqa: E402
from push_kids.platform.config import Settings  # noqa: E402
from push_kids.platform.database import Database  # noqa: E402

ENV = "prod-d2g14rwoycac6b45d"
SOURCE_SHA = "a70bde460a9a7569f6d7cbd93160473f4ae31a1ea8ff6e2a9a5ba655efe33241"
BLUEPRINT_SHA = "4b531d96df7a2da2f119c554518291917d8e07f4f6aa4672071b498c69d9295e"
PRIVATE_FILE_CAP = 8 * 1024 * 1024


def private_read(path: Path) -> bytes:
    with path.open("rb") as stream:
        raw = stream.read(PRIVATE_FILE_CAP + 1)
    if len(raw) > PRIVATE_FILE_CAP:
        raise ValueError("catalog_private_file_cap")
    return raw


def private_write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(descriptor, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


class OfficialStorage:
    def __init__(self, receipt_path: Path):
        self.receipt_path = receipt_path
        self.receipts: list[dict] = []

    def _call(self, mode: str, inventory: dict) -> dict:
        child_env = dict(os.environ)
        child_env.pop("DEBUG", None)
        result = subprocess.run(
            ["node", str(ROOT / "tools/release/catalog_storage.cjs")],
            input=json.dumps({"mode": mode, "env": ENV, "objects": inventory["objects"]}),
            text=True,
            capture_output=True,
            timeout=600,
            env=child_env,
            check=False,
        )
        try:
            payload = json.loads(result.stdout)
        except (ValueError, TypeError):
            raise RuntimeError("catalog_storage_invalid_receipt") from None
        if result.returncode or "error" in payload:
            code = payload.get("error", "catalog_storage_failed")
            raise RuntimeError(
                code if re.fullmatch(r"catalog_storage_[a-z_]+", code) else "catalog_storage_failed"
            )
        self.receipts.append({"mode": mode, **payload})
        private_write(self.receipt_path, self.receipts)
        return payload

    def inventory(self, inventory: dict) -> dict:
        return self._call("inventory", inventory)

    def delete_and_verify(self, inventory: dict) -> dict:
        return self._call("delete", inventory)

    def verify_absent(self, inventory: dict) -> dict:
        for attempt in range(3):
            try:
                return self._call("verify", inventory)
            except RuntimeError as error:
                if str(error) != "catalog_storage_late_object" or attempt == 2:
                    raise
                self._call("delete", inventory)
        raise RuntimeError("catalog_storage_verification_failed")


def database() -> Database:
    config = dotenv_values(ROOT / ".env")
    return Database(
        Settings(
            _env_file=None,
            PUSH_KIDS_ENV="cloud",
            MYSQL_ADDRESS=config["MYSQL_ADMIN_ADDRESS"],
            MYSQL_USERNAME=config["MYSQL_ADMIN_USERNAME"],
            MYSQL_PASSWORD=config["MYSQL_ADMIN_PASSWORD"],
            MYSQL_DATABASE="push_kids",
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("prepare", "freeze", "apply", "verify", "inventory", "reconfirm")
    )
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--blueprint", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    db = database()
    reset = CatalogReset(db.session_factory)
    receipt = args.manifest.with_name("catalog-reset-result.private.json")
    storage = OfficialStorage(args.manifest.with_name("catalog-storage-receipts.private.json"))
    manifest = None
    try:
        db.verify_cloud_schema(verify_triggers=True)
        if args.mode == "prepare":
            if args.manifest.exists():
                raise ValueError("catalog_manifest_already_exists")
            source_raw, blueprint_raw = private_read(args.source), private_read(args.blueprint)
            if (
                hashlib.sha256(source_raw).hexdigest() != SOURCE_SHA
                or hashlib.sha256(blueprint_raw).hexdigest() != BLUEPRINT_SHA
            ):
                raise ValueError("catalog_approved_source_digest_mismatch")
            source = json.loads(source_raw)
            design = json.loads(blueprint_raw)
            targets = [
                {key: row[key] for key in ("code", "name", "subject_id", "rules")}
                for row in source["targets"]
            ]
            blueprint = [
                {"code": item[1], "offset": day["offset"]}
                for day in design["first_review_days"]
                for item in day["items"]
            ]
            manifest = reset.prepare(source["family"], source["child"], targets, blueprint)
            private_write(args.manifest, manifest)
            result = {
                "state": "prepared",
                "digest": manifest["digest"],
                "dry_run": "PASS",
                "old_submissions": len(manifest["submissions"]),
                "old_knowledge": len(manifest["knowledge"]),
                "media_objects": len(manifest["media"]["objects"]),
                "start_on": manifest["start_on"],
            }
        else:
            manifest = json.loads(private_read(args.manifest))
            if args.mode == "reconfirm":
                if (
                    args.output is None
                    or args.output.exists()
                    or args.output.resolve() == args.manifest.resolve()
                ):
                    raise ValueError("catalog_reconfirmation_requires_new_file")
                refreshed = reset.reconfirm(manifest)
                private_write(args.output, refreshed)
                result = {
                    "state": "frozen_reconfirmed",
                    "digest": refreshed["digest"],
                    "supersedes_digest": manifest["digest"],
                    "dry_run": "PASS",
                    "start_on": refreshed["start_on"],
                }
            elif args.mode == "freeze":
                reset.freeze(manifest)
                result = {"state": "frozen", "digest": manifest["digest"]}
            elif args.mode == "inventory":
                result = storage.inventory(manifest["media"])
            elif args.mode == "apply":
                result = reset.apply(manifest, storage)
            else:
                storage.verify_absent(manifest["media"])
                with db.session_factory() as session:
                    marker = get_receipt(
                        session, manifest["family"], manifest["child"], manifest["digest"]
                    )
                    profile = session.get(Child, manifest["child"])
                    if marker is None or marker["state"] != "verified" or profile.deleting:
                        raise ValueError("catalog_not_verified")
                    result = {"state": "verified", "digest": manifest["digest"]}
        private_write(receipt, result)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as error:
        code = str(error)
        if not re.fullmatch(r"catalog_[a-z_]+", code):
            code = "catalog_" + type(error).__name__.lower()
        state = "failed"
        committed = False
        if manifest is not None and args.mode in {"freeze", "apply", "verify"}:
            try:
                with db.session_factory() as session:
                    profile = session.get(Child, manifest["child"])
                    marker = get_receipt(
                        session, manifest["family"], manifest["child"], manifest["digest"]
                    )
                    state = (
                        "failed_frozen" if profile is not None and profile.deleting else "failed"
                    )
                    committed = marker is not None
            except Exception:
                state = "failed_state_unknown"
        result = {
            "state": state,
            "error": code,
            "operation": args.mode,
            "database_committed": committed,
        }
        private_write(receipt, result)
        print(json.dumps(result))
        return 1
    finally:
        db.engine.dispose()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print(json.dumps({"state": "failed", "error": "catalog_bootstrap_failed"}))
        raise SystemExit(1) from None
