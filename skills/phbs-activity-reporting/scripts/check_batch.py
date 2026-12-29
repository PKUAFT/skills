"""Read-only checks for a private copy of the activity ledger. Python 3.11+."""

import argparse
import csv
import hashlib
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "活动台账.csv"
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif", ".bmp", ".tif", ".tiff"}


def local_file(root, value, *, directory=False):
    """Accept only paths under the ledger's own working directory."""
    if not value or Path(value).is_absolute():
        return None
    path = (root / value).resolve()
    if not path.is_relative_to(root) or path == root:
        return None
    if directory:
        return path if path.is_dir() else None
    return path if path.is_file() and path.stat().st_size else None


def audit(args):
    with TEMPLATE.open(encoding="utf-8-sig", newline="") as f:
        fields = next(csv.reader(f))
    with args.ledger.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        columns = reader.fieldnames or []
        if len(set(columns)) != len(columns) or any(not col.strip() for col in columns):
            raise ValueError("台账列名不能重复或留空")
        if missing := [field for field in fields if field not in columns]:
            raise ValueError("缺少模板列 " + "、".join(missing))
        rows = list(reader)

    root = args.ledger.resolve().parent
    errors, warnings, seen = [], [], {}
    submitted = total = 0

    if not rows:
        errors.append("台账为空")
    if args.expected is not None and len(rows) != args.expected:
        errors.append(f"台账有 {len(rows)} 行，预期 {args.expected} 场")

    def unique(tag, kind, value):
        other = seen.setdefault((kind, value), tag)
        if other != tag:
            errors.append(f"{tag} 与{other}的{kind}相同，请核对")

    for line, raw in enumerate(rows, 1):
        tag = f"第{line}场"
        if None in raw or None in raw.values():
            errors.append(f"{tag} 列数不符，请检查逗号和引号")
            continue
        row = {key: value.strip() for key, value in raw.items()}
        missing = [key for key in fields[:9] if not row[key]]
        if missing:
            errors.append(f"{tag} 缺少 {'、'.join(missing)}")
        try:
            if row["日期"] and date.fromisoformat(row["日期"]).isoformat() != row["日期"]:
                raise ValueError
        except ValueError:
            errors.append(f"{tag} 日期应为 YYYY-MM-DD")

        if row["编号"]:
            unique(tag, "编号", row["编号"])
        if row["日期"] and row["活动名称"]:
            unique(tag, "日期和活动名称", (row["日期"], row["活动名称"]))
        summary = row["总结材料"]
        url = urlsplit(summary)
        if not (url.scheme in {"http", "https"} and url.hostname):
            report = local_file(root, summary)
            if report:
                unique(tag, "总结文件路径", report)
            else:
                errors.append(f"{tag} 缺少有效总结文件或网址")

        status, receipt = row["提交状态"], row["回执编号"]
        proof = row["成功页凭据"]
        if status not in {"待补", "待提交", "待核验", "已提交"}:
            errors.append(f"{tag} 提交状态无效")
        if status == "已提交":
            submitted += 1
            if not receipt and not proof:
                errors.append(f"{tag} 已提交但缺少回执或成功页凭据")
        elif args.final or status != "待提交" or receipt or proof:
            errors.append(f"{tag} 状态为「{status}」，请先核对，勿直接重交")
        if receipt:
            unique(tag, "回执编号", receipt)
        if proof:
            page = local_file(root, proof)
            if page:
                unique(tag, "成功页凭据路径", page)
            else:
                errors.append(f"{tag} 成功页凭据文件缺失或路径无效")

        folder = local_file(root, row["照片目录"], directory=True)
        if not folder:
            errors.append(f"{tag} 照片目录缺失或路径无效")
            continue
        unique(tag, "照片目录", folder)
        hashes = set()
        count = 0
        for photo in sorted(folder.iterdir()):
            if photo.name == ".DS_Store":
                continue
            if (
                photo.is_symlink()
                or not photo.is_file()
                or photo.name.startswith(".")
                or photo.suffix.lower() not in IMAGES
            ):
                errors.append(f"{tag} 照片夹有其他文件、目录或链接，请筛查")
                continue
            size = photo.stat().st_size
            if not size or (args.max_mib and size > args.max_mib * 1024**2):
                errors.append(f"{tag} 第{count + 1}张为空或超限")
            with photo.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            unique(tag, "照片内容", digest)
            hashes.add(digest)
            count += 1
        total += count
        if not count or (args.photos is not None and count != args.photos):
            errors.append(f"{tag} 照片数不符，实际 {count} 张")
        if count > len(hashes):
            target = warnings if row["同图说明"] else errors
            target.append(
                f"{tag} {count} 张中只有 {len(hashes)} 张不同，请核实同图规则、授权和披露"
            )

    print(f"台账 {len(rows)} 场，图片 {total} 个，标为已提交 {submitted} 场")
    for label, messages in (("需处理", errors), ("需人工核对", warnings)):
        for message in dict.fromkeys(messages):
            print(f"[{label}] {message}")
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path, help="私有台账 CSV")
    parser.add_argument("--expected", type=int, help="本批场次")
    parser.add_argument("--photos", type=int, help="每场图片文件数")
    parser.add_argument("--max-mib", type=float, help="单图上限，单位 MiB")
    parser.add_argument(
        "--final", action="store_true", help="要求每场已提交且有唯一回执或成功页文件"
    )
    options = parser.parse_args()
    for number in (options.expected, options.photos, options.max_mib):
        if number is not None and not 0 < number < float("inf"):
            parser.error("场次、照片数和大小上限须为正数")
    try:
        raise SystemExit(audit(options))
    except (OSError, ValueError, RuntimeError, csv.Error) as exc:
        parser.error(str(exc))
