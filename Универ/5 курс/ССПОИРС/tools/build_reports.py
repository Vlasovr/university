#!/usr/bin/env python3
"""Многопроходная сборка отчётов СТП 01-2024 (DOCX + PDF) и нормоконтроль для ЛР 1–9."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from report_common import build_multipass_report
from report_labs_1_5 import (
    REFS_NET,
    TOC_STANDARD,
    build_lab1_doc,
    build_lab2_doc,
    build_lab3_doc,
    build_lab4_doc,
    build_lab5_doc,
)
from report_labs_6_9 import (
    REFS_MPI,
    build_lab6_doc,
    build_lab7_doc,
    build_lab8_doc,
    build_lab9_doc,
)

BUILDERS = {
    1: (build_lab1_doc, len(REFS_NET)),
    2: (build_lab2_doc, len(REFS_NET)),
    3: (build_lab3_doc, len(REFS_NET)),
    4: (build_lab4_doc, len(REFS_NET)),
    5: (build_lab5_doc, len(REFS_NET)),
    6: (build_lab6_doc, len(REFS_NET)),
    7: (build_lab7_doc, len(REFS_MPI)),
    8: (build_lab8_doc, len(REFS_MPI)),
    9: (build_lab9_doc, len(REFS_MPI)),
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Сборка отчётов СТП 01-2024 (DOCX + PDF) для ЛР 1–9.")
    parser.add_argument("--labs", default="1,2,3,4,5,6,7,8,9", help="Список номеров лаб через запятую")
    args = parser.parse_args()

    selected = [int(x.strip()) for x in args.labs.split(",") if x.strip()]
    for lab_num in selected:
        if lab_num not in BUILDERS:
            raise ValueError(f"Неизвестный номер ЛР: {lab_num}")
        builder_fn, refs_count = BUILDERS[lab_num]
        build_multipass_report(lab_num, TOC_STANDARD, refs_count, builder_fn)
    return 0


if __name__ == "__main__":
    sys.exit(main())
