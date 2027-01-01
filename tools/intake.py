"""Bind a private source ledger to PDF bytes, a trusted plan and optional excerpt."""
import argparse
import csv
from hashlib import sha256
import json
import re
import sys
from contextlib import ExitStack

if __package__:
    from . import batches
    from .source_audit import excerpt_pages
    from .validate_bundle import checked_path, encode, require, schema_check
else:
    import batches
    from source_audit import excerpt_pages
    from validate_bundle import checked_path, encode, require, schema_check

SCHEMA = json.loads((batches.ROOT / "schema/excerpt.schema.json").read_bytes())
PUBLICATION = dict(registration="11-1431000-100062-14", revised="2026-03-12",
                   effective="2026-03-13", referencePages=[1, 3, 834])


class Unreadable(Exception):
    """No reliable PDF reading available."""


def open_pdf(raw):
    try:
        import pymupdf
        doc = pymupdf.open(stream=raw, filetype="pdf")
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        raise Unreadable("PyMuPDF 설치 및 PDF 열기 확인 필요") from error
    if doc.needs_pass or doc.is_repaired or not len(doc):
        doc.close()
        raise Unreadable("잠김·손상·빈 문서 확인 필요")
    return doc


def printed_index():
    with (batches.ROOT / "docs/batches.csv").open(encoding="utf-8-sig", newline="") as f:
        return {int(k): v for row in csv.DictReader(f)
                for k, v in (pair.split("=") for pair in row["printed_pages_detected"].split())}


def inspect_page(page, compare):
    try:
        words = page.get_text("words")
        labels = [w[4] for w in words if w[1] > .9 * page.rect.height
                  and re.fullmatch(r"[0-9]{1,5}|[ivxl]+", w[4])]
        text = " ".join(w[4] for w in words)
        result = dict(footerCandidates=labels, textSha256=sha256(text.encode()).hexdigest(),
                      checkImage=len(text.strip()) < 100)
        if compare:
            image = page.get_pixmap(dpi=96, alpha=False)
            result["renderSha256"] = sha256(image.tobytes("png")).hexdigest()
        return result
    except (RuntimeError, ValueError, OSError) as error:
        raise Unreadable("쪽 판독 실패") from error


def inspect(raw, plan, request=None, excerpt=None):
    digest = sha256(raw).hexdigest()
    require(isinstance(plan, dict) and digest == plan.get("sourceSha256"), "원문 해시 불일치")
    require(type(plan.get("pageCount")) is int, "쪽수 정수 필요")
    spans = batches.check_plan(plan, digest)
    require("originalPages" not in plan, "발췌 계획 대신 전체 원본 계획 필요")
    require(excerpt is None or request is not None, "발췌 범위 대장 필요")
    if request is not None:
        schema_check(batches.Draft202012Validator(SCHEMA), request)
        selected = excerpt_pages(request, plan["pageCount"])
    else:
        selected = range(1, plan["pageCount"] + 1)

    known = digest == batches.KR7
    labels = printed_index() if known else {}
    record = dict(sourceSha256=digest, bytes=len(raw), edition=plan["edition"],
                  publication=PUBLICATION if known else None, semanticReview="NOT_RUN",
                  scope="UNCONFIRMED", excerptSha256=sha256(excerpt).hexdigest() if excerpt is not None else None)
    try:
        with ExitStack() as stack:
            doc = stack.enter_context(open_pdf(raw))
            require(len(doc) == plan["pageCount"], "원문 쪽수 불일치")
            part = stack.enter_context(open_pdf(excerpt)) if excerpt is not None else None
            if part is not None:
                require(len(part) == len(selected), "발췌 쪽수 불일치")
            try:
                toc = doc.get_toc()
            except (ValueError, OSError) as error:
                raise Unreadable("목차 판독 실패") from error
            require(all(1 <= row[2] <= len(doc) for row in toc), "목차 쪽 범위 오류")
            pages = []
            for pos, number in enumerate(selected):
                row = inspect_page(doc[number - 1], part is not None)
                if part is not None:
                    copy = inspect_page(part[pos], True)
                    require(copy == row, f"발췌 {pos+1}쪽과 원본 {number}쪽 불일치")
                    if not row["footerCandidates"] and row["checkImage"]:
                        raise Unreadable(f"원본 {number}쪽 발췌 식별 수동 확인 필요")
                printed = labels.get(number)
                if request is not None:
                    claimed = request["pages"][pos]["printed"]
                    require(printed is None or printed == claimed, f"원본 {number}쪽 인쇄 번호 불일치")
                    printed = claimed
                if printed is not None:
                    if not row["footerCandidates"]:
                        raise Unreadable(f"원본 {number}쪽 인쇄 번호 판독 필요")
                    require(printed in row["footerCandidates"], f"원본 {number}쪽 하단 번호 불일치")
                batch = next(k for k, r in spans.items() if r["start"] <= number <= r["end"])
                pages.append(dict(row, original=number, printed=printed, batch=batch,
                                  excerptPage=pos+1 if part is not None else None))
            if not any(r["textSha256"] != sha256(b"").hexdigest() for r in pages):
                raise Unreadable("텍스트 없음. 원본 이미지 확인 필요")
            record.update(scope="MATCH", pageCount=len(doc), toc=toc, pages=pages,
                          batchCount=len(spans), request=request)
    except (Unreadable, RuntimeError) as error:
        record["reason"] = str(error)
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--plan", help="신뢰한 원본 계획. 기본값 KR7")
    parser.add_argument("--request", help="요청 범위와 물리·인쇄 쪽 대응 JSON")
    parser.add_argument("--excerpt", help="원본에서 추출한 PDF")
    parser.add_argument("--check", help="기존 입력 대장과 재계산 대조")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        out = checked_path(args.out)
        plan = batches.read(args.plan) if args.plan else batches.kr7_plan("1", "A")
        raw = checked_path(args.pdf).read_bytes()
        result = inspect(raw, plan, batches.read(args.request) if args.request else None,
                         checked_path(args.excerpt).read_bytes() if args.excerpt else None)
        if args.check and result["scope"] == "MATCH":
            require(encode(batches.read(args.check)) == encode(result), "기존 대장 재계산 불일치")
        out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with out.open("xb") as stream:
            stream.write(encode(result))
        print(json.dumps(dict(scope=result["scope"], pages=len(result.get("pages", [])),
                              reason=result.get("reason")), ensure_ascii=False))
        return 0 if result["scope"] == "MATCH" else 3
    except (OSError, ValueError, RecursionError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
