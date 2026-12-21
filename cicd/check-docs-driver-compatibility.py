#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Check driver metadata against COMPATIBILITY.md."""

import argparse
import ast
import sys
from pathlib import Path

TOP_DIR = Path(__file__).resolve().parent.parent
DRIVER_ROOT = TOP_DIR / "src/wy_qcos/driver"
CONSTANT_FILE = TOP_DIR / "src/wy_qcos/common/constant.py"
DEFAULT_COMPATIBILITY_FILE = Path("COMPATIBILITY.md")
SECTION_HEADING = "# 量子真机/测控/模拟器驱动兼容性"
HEADERS = [
    "驱动名称",
    "厂商/社区",
    "驱动类名",
    "驱动版本",
    "技术路线",
    "最大量子比特数",
    "转译器",
    "是否可用",
    "驱动描述",
]
TABLE_SEPARATOR = (
    "|:-------------------------------|:-----------|:-----------------------|"
    ":------|:-------|:--------|:-------|:-------|"
    ":------------------------------------|"
)
ATTRIBUTES = {
    "alias_name",
    "vendor_name",
    "version",
    "tech_type",
    "max_qubits",
    "transpiler",
    "deprecated",
    "description",
}


def evaluate_constant(node, constants):
    """Evaluate constants that reference earlier constant definitions."""
    if isinstance(node, ast.Name) and node.id in constants:
        return constants[node.id]
    if isinstance(node, ast.Dict):
        return {
            evaluate_constant(key, constants): evaluate_constant(
                value, constants
            )
            for key, value in zip(node.keys, node.values)
        }
    return ast.literal_eval(node)


def load_constants():
    """Load literal constants without importing QCOS dependencies."""
    tree = ast.parse(CONSTANT_FILE.read_text(encoding="utf-8"))
    constant_class = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "Constant"
    )
    constants = {}
    for node in constant_class.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        try:
            constants[target.id] = evaluate_constant(node.value, constants)
        except (TypeError, ValueError):
            pass
    return constants


def load_classes():
    """Load driver class definitions and identify concrete drivers."""
    classes = {}
    concrete = set()
    for path in sorted(DRIVER_ROOT.rglob("driver_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            if not node.name.startswith("Driver"):
                continue
            if node.name in classes:
                raise ValueError(f"Duplicate driver class: {node.name}")
            classes[node.name] = {"node": node, "path": path}
            if not path.stem.endswith(
                ("_base", "_manager", "_errors")
            ) and not node.name.endswith("Base"):
                concrete.add(node.name)
    return classes, concrete


def build_driver_rows(classes, concrete, constants):
    """Resolve driver metadata through the class inheritance chain."""
    resolved = {}

    def evaluate(node, path):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "Constant"
        ):
            if node.attr not in constants:
                raise ValueError(
                    f"{path}:{node.lineno}: unknown Constant.{node.attr}"
                )
            return constants[node.attr]
        try:
            return ast.literal_eval(node)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"{path}:{node.lineno}: driver metadata must be a literal "
                "or Constant attribute"
            ) from error

    def resolve(class_name, stack=()):
        if class_name in resolved:
            return resolved[class_name]
        if class_name in stack:
            raise ValueError(f"Driver inheritance cycle: {class_name}")
        record = classes[class_name]
        class_node = record["node"]
        values = {}
        for base in reversed(class_node.bases):
            base_name = base.id if isinstance(base, ast.Name) else None
            if base_name in classes:
                values.update(resolve(base_name, stack + (class_name,)))
        init_node = next(
            (
                node
                for node in class_node.body
                if (
                    isinstance(node, ast.FunctionDef)
                    and node.name == "__init__"
                )
            ),
            None,
        )
        if init_node is not None:
            for statement in init_node.body:
                if isinstance(statement, ast.Assign):
                    targets = statement.targets
                    value_node = statement.value
                elif isinstance(statement, ast.AnnAssign):
                    targets = [statement.target]
                    value_node = statement.value
                else:
                    continue
                if len(targets) != 1 or value_node is None:
                    continue
                target = targets[0]
                if (
                    isinstance(target, ast.Attribute)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"
                    and target.attr in ATTRIBUTES
                ):
                    values[target.attr] = evaluate(value_node, record["path"])
        resolved[class_name] = values
        return values

    tech_type_info = constants["TECH_TYPE_INFO"]
    rows = {}
    for class_name in sorted(concrete):
        values = resolve(class_name)
        missing = ATTRIBUTES - values.keys()
        if missing:
            raise ValueError(
                f"{class_name}: unresolved metadata: {sorted(missing)}"
            )
        for attribute in (
            "alias_name",
            "vendor_name",
            "version",
            "transpiler",
            "description",
        ):
            if not isinstance(values[attribute], str) or not values[attribute]:
                raise ValueError(
                    f"{class_name}: invalid {attribute}: {values[attribute]!r}"
                )
        if not isinstance(values["deprecated"], bool):
            raise ValueError(f"{class_name}: deprecated must be boolean")
        tech_type = values["tech_type"]
        if tech_type not in tech_type_info:
            raise ValueError(f"{class_name}: unknown tech_type: {tech_type}")
        rows[class_name] = {
            "驱动名称": values["alias_name"],
            "厂商/社区": values["vendor_name"],
            "驱动类名": class_name,
            "驱动版本": values["version"],
            "技术路线": tech_type_info[tech_type]["alias_name"],
            "最大量子比特数": str(values["max_qubits"]),
            "转译器": values["transpiler"],
            "是否可用": "×" if values["deprecated"] else "√",
            "驱动描述": values["description"],
        }
    return rows


def parse_table_row(line):
    """Parse a simple Markdown table row."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def find_driver_table(lines):
    """Locate the driver table and return its boundaries and lines."""
    try:
        section_start = lines.index(SECTION_HEADING)
    except ValueError as error:
        raise ValueError(f"Missing section: {SECTION_HEADING}") from error
    section_end = next(
        (
            index
            for index in range(section_start + 1, len(lines))
            if lines[index].startswith("# ")
        ),
        len(lines),
    )
    table_start = next(
        (
            index
            for index in range(section_start + 1, section_end)
            if lines[index].strip().startswith("|")
        ),
        None,
    )
    if table_start is None:
        raise ValueError(f"Missing driver table in section: {SECTION_HEADING}")
    table_end = table_start
    while table_end < section_end and lines[table_end].strip().startswith("|"):
        table_end += 1
    table_lines = lines[table_start:table_end]
    if len(table_lines) < 2:
        raise ValueError("Driver table must include a header and separator")
    return table_start, table_end, table_lines


def driver_sort_key(row):
    """Return the required vendor and driver-name sort key."""
    return row["厂商/社区"], row["驱动名称"]


def check_documentation(expected_rows, compatibility_file):
    """Compare the compatibility table with resolved driver metadata."""
    lines = compatibility_file.read_text(encoding="utf-8").splitlines()
    _, _, table_lines = find_driver_table(lines)

    errors = []
    headers = parse_table_row(table_lines[0])
    if headers != HEADERS:
        errors.append(f"table header expected {HEADERS}, found {headers}")
    if "驱动类名" not in headers:
        errors.append("table header must contain 驱动类名")
        return errors

    documented_rows = {}
    documented_order = []
    for line in table_lines[2:]:
        cells = parse_table_row(line)
        if len(cells) != len(headers):
            errors.append(f"invalid table row: {line}")
            continue
        row = dict(zip(headers, cells))
        class_name = row["驱动类名"]
        if class_name in documented_rows:
            errors.append(f"duplicate driver row: {class_name}")
            continue
        documented_rows[class_name] = row
        documented_order.append(class_name)

    for class_name in sorted(expected_rows.keys() - documented_rows.keys()):
        expected = " | ".join(
            expected_rows[class_name][header] for header in HEADERS
        )
        errors.append(
            f"missing driver row: {class_name}; expected: {expected}"
        )
    for class_name in sorted(documented_rows.keys() - expected_rows.keys()):
        errors.append(f"unknown driver row: {class_name}")
    for class_name in sorted(expected_rows.keys() & documented_rows.keys()):
        expected_row = expected_rows[class_name]
        documented_row = documented_rows[class_name]
        for header in HEADERS:
            if header not in headers:
                continue
            expected = expected_row[header]
            documented = documented_row[header]
            if documented != expected:
                errors.append(
                    f"{class_name}: {header} expected {expected!r}, "
                    f"found {documented!r}"
                )

    expected_order = sorted(
        expected_rows,
        key=lambda class_name: driver_sort_key(expected_rows[class_name]),
    )
    documented_common_order = [
        class_name
        for class_name in documented_order
        if class_name in expected_rows
    ]
    expected_common_order = [
        class_name
        for class_name in expected_order
        if class_name in documented_rows
    ]
    for index, (documented, expected) in enumerate(
        zip(documented_common_order, expected_common_order)
    ):
        if documented != expected:
            errors.append(
                f"driver row order mismatch at position {index + 1}: "
                f"expected {expected!r}, found {documented!r}; "
                "sort by 厂商/社区, then 驱动名称"
            )
            break
    return errors


def render_driver_table(expected_rows):
    """Render the driver table sorted by vendor and driver name."""
    table_lines = [
        f"| {' | '.join(HEADERS)} |",
        TABLE_SEPARATOR,
    ]
    sorted_rows = sorted(
        expected_rows.values(),
        key=driver_sort_key,
    )
    for row in sorted_rows:
        table_lines.append(
            f"| {' | '.join(row[header] for header in HEADERS)} |"
        )
    return table_lines


def update_documentation(expected_rows, compatibility_file):
    """Replace only the driver table and preserve other documentation."""
    lines = compatibility_file.read_text(encoding="utf-8").splitlines()
    table_start, table_end, _ = find_driver_table(lines)
    updated_lines = (
        lines[:table_start]
        + render_driver_table(expected_rows)
        + lines[table_end:]
    )
    with compatibility_file.open(
        "w", encoding="utf-8", newline="\n"
    ) as stream:
        stream.write("\n".join(updated_lines) + "\n")


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-e",
        "--edit",
        action="store_true",
        help="update the driver table in the compatibility file",
    )
    parser.add_argument(
        "-f",
        "--filepath",
        type=Path,
        default=DEFAULT_COMPATIBILITY_FILE,
        help=(
            "path to COMPATIBILITY.md "
            "(default: current directory/COMPATIBILITY.md)"
        ),
    )
    return parser.parse_args()


def main():
    """Check or update driver compatibility documentation."""
    args = parse_arguments()
    if not args.filepath.is_file():
        print(
            f"Compatibility file not found: {args.filepath}",
            file=sys.stderr,
        )
        return 1

    constants = load_constants()
    classes, concrete = load_classes()
    expected_rows = build_driver_rows(classes, concrete, constants)
    if args.edit:
        update_documentation(expected_rows, args.filepath)
        print(
            f"Updated driver compatibility documentation: {args.filepath} "
            f"({len(expected_rows)} drivers)"
        )
        return 0

    errors = check_documentation(expected_rows, args.filepath)
    if errors:
        print(
            "Driver compatibility documentation is outdated:",
            file=sys.stderr,
        )
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print(
            f"Update {args.filepath} to match the code, or run with --edit.",
            file=sys.stderr,
        )
        return 1
    print(
        "Driver compatibility documentation is current: "
        f"{len(expected_rows)} drivers"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
