import json
import os
import re
from collections import defaultdict

import pandas as pd


WEEKDAY_LABELS = [
    "\u4e00",
    "\u4e8c",
    "\u4e09",
    "\u56db",
    "\u4e94",
]
BLOCK_LABELS = [
    "\u4e00\u4e8c\u8282",
    "\u4e09\u56db\u8282",
    "\u4e94\u516d\u8282",
    "\u4e03\u516b\u8282",
    "\u4e5d\u5341\u8282",
]
DEPARTMENTS = [
    "\u5ba3\u4f20\u90e8",
    "\u804c\u89c4\u90e8",
    "\u529e\u516c\u5ba4",
    "\u4e8b\u52a1\u90e8",
]
SEMESTER_START = "2026-03-02"


def normalize_text(text: str) -> str:
    text = str(text or "")
    replacements = {
        "\uff08": "(",
        "\uff09": ")",
        "\uff1a": ":",
        "\uff0c": ",",
        "\u3001": ",",
        "\uff1b": ",",
        ";": ",",
        "\u3002": ".",
        "\u2014": "-",
        "\u2013": "-",
        "\uff0d": "-",
        "\u201c": "",
        "\u201d": "",
        " ": "",
        "\u3000": "",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"(?<=\d)[.](?=\d)", ",", text)
    text = re.sub(r"(\d),-(\d)", r"\1-\2", text)
    text = text.replace("[", "").replace("]", "")
    text = text.replace("（（（", "(").replace("（（", "(")
    text = text.replace("(((", "(").replace("((", "(")
    text = text.replace(")))", ")").replace("))", ")")
    text = re.sub(r",+", ",", text)
    text = re.sub(r"\n+", "\n", text).strip()
    return text


def parse_weeks(spec: str) -> list[int]:
    spec = normalize_text(spec)
    weeks = set()

    for token in filter(None, spec.split(",")):
        token = token.strip()
        if not token:
            continue

        modifier = ""
        if "\u53cc\u5468" in token:
            modifier = "double"
            token = token.replace("\u53cc\u5468", "")
        elif "\u5355\u5468" in token:
            modifier = "single"
            token = token.replace("\u5355\u5468", "")

        token = token.strip("-")
        if not token:
            continue

        range_match = re.fullmatch(r"(\d+)-(\d+)", token)
        single_match = re.fullmatch(r"(\d+)", token)

        if range_match:
            start, end = map(int, range_match.groups())
            if start > end:
                start, end = end, start
            values = range(start, end + 1)
            if modifier == "double":
                weeks.update(number for number in values if number % 2 == 0)
            elif modifier == "single":
                weeks.update(number for number in values if number % 2 == 1)
            else:
                weeks.update(values)
            continue

        if single_match:
            week = int(single_match.group(1))
            if 1 <= week <= 30:
                weeks.add(week)
            continue

        digits = [int(value) for value in re.findall(r"\d+", token)]
        if len(digits) == 2 and "-" in token:
            start, end = digits
            if start > end:
                start, end = end, start
            values = range(start, end + 1)
            if modifier == "double":
                weeks.update(number for number in values if number % 2 == 0)
            elif modifier == "single":
                weeks.update(number for number in values if number % 2 == 1)
            else:
                weeks.update(values)
        else:
            for week in digits:
                if 1 <= week <= 30:
                    weeks.add(week)

    return sorted(week for week in weeks if 1 <= week <= 19)


def split_department_sections(cell_text: str) -> list[tuple[str, str]]:
    normalized = normalize_text(cell_text)
    pattern = re.compile(r"(\u5ba3\u4f20\u90e8|\u804c\u89c4\u90e8|\u529e\u516c\u5ba4|\u4e8b\u52a1\u90e8):")
    matches = list(pattern.finditer(normalized))
    sections = []

    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(normalized)
        department = match.group(1)
        content = normalized[start:end].strip()
        if content:
            sections.append((department, content))

    return sections


def parse_department_entries(content: str) -> list[tuple[str, list[int]]]:
    entries = []
    pattern = re.compile(r"([^()]+?)\(([^()]*)\)")

    for name, weeks_spec in pattern.findall(content):
        cleaned_name = re.sub(r"^[,.\-]+|[,.\-]+$", "", name).strip()
        cleaned_name = cleaned_name.replace("\u5ba3\u4f20\u90e8:", "")
        cleaned_name = cleaned_name.replace("\u804c\u89c4\u90e8:", "")
        cleaned_name = cleaned_name.replace("\u529e\u516c\u5ba4:", "")
        cleaned_name = cleaned_name.replace("\u4e8b\u52a1\u90e8:", "")
        if not cleaned_name:
            continue

        weeks = parse_weeks(weeks_spec)
        if not weeks:
            continue

        entries.append((cleaned_name, weeks))

    return entries


def build_dataset() -> dict:
    current_dir = os.getcwd()
    workbook_name = next(name for name in os.listdir(current_dir) if name.lower().endswith(".xls"))
    workbook_path = os.path.join(current_dir, workbook_name)
    sheet = pd.read_excel(workbook_path, sheet_name=0, header=None).fillna("")

    entries_map: dict[tuple[int, str, str, str], set[int]] = defaultdict(set)

    for row_index, block_label in enumerate(BLOCK_LABELS, start=1):
        for column_index, weekday_label in enumerate(WEEKDAY_LABELS, start=1):
            cell_text = str(sheet.iat[row_index, column_index] or "")
            for department, department_text in split_department_sections(cell_text):
                for name, weeks in parse_department_entries(department_text):
                    key = (column_index, block_label, department, name)
                    entries_map[key].update(weeks)

    entries = []
    for (weekday, block, department, name), weeks in sorted(entries_map.items()):
        entries.append(
            {
                "weekday": weekday,
                "weekdayLabel": WEEKDAY_LABELS[weekday - 1],
                "block": block,
                "department": department,
                "name": name,
                "weeks": sorted(weeks),
            }
        )

    unique_names = sorted({(entry["name"], entry["department"]) for entry in entries})

    return {
        "semesterStart": SEMESTER_START,
        "sourceFile": workbook_name,
        "weekdays": WEEKDAY_LABELS,
        "blocks": BLOCK_LABELS,
        "entries": entries,
        "personCount": len(unique_names),
        "entryCount": len(entries),
        "departmentCount": len(DEPARTMENTS),
    }


def main() -> None:
    dataset = build_dataset()
    output_path = os.path.join(os.getcwd(), "schedule-data.js")
    with open(output_path, "w", encoding="utf-8") as file:
        file.write("window.SCHEDULE_DATA = ")
        json.dump(dataset, file, ensure_ascii=False, separators=(",", ":"))
        file.write(";\n")

    print(f"Generated {output_path}")
    print(f"People: {dataset['personCount']}, entries: {dataset['entryCount']}")


if __name__ == "__main__":
    main()
