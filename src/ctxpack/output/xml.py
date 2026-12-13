import xml.etree.ElementTree as ET
from pathlib import Path

from ctxpack.core.optimizer import SelectionResult


def render_xml(
    task: str,
    selection: SelectionResult,
    root: str | Path,
) -> str:
    """Render selected project files as an XML context package."""
    project_root = Path(root).resolve()

    package = ET.Element("ctxpack")

    task_element = ET.SubElement(package, "task")
    task_element.text = task

    budget = ET.SubElement(package, "token_budget")
    ET.SubElement(budget, "maximum").text = str(selection.max_tokens)
    ET.SubElement(budget, "reserved").text = str(selection.reserved_tokens)
    ET.SubElement(budget, "estimated_usage").text = str(selection.total_tokens)
    ET.SubElement(budget, "remaining").text = str(selection.remaining_tokens)
    ET.SubElement(budget, "estimation_method").text = "character-based approximation"

    selected_element = ET.SubElement(package, "selected_files")

    for item in selection.selected_files:
        relative_path = Path(item.path)

        if relative_path.is_absolute():
            raise ValueError(f"Absolute file paths are not allowed: {item.path}")

        file_path = (project_root / relative_path).resolve()

        if not file_path.is_relative_to(project_root):
            raise ValueError(f"File path escapes project root: {item.path}")

        if not file_path.is_file():
            raise ValueError(f"Selected file is no longer available: {item.path}")

        content = file_path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        file_element = ET.SubElement(selected_element, "file")
        file_element.set("path", item.path)
        file_element.set("estimated_tokens", str(item.estimated_tokens))
        file_element.set("relevance_score", f"{item.relevance_score:.2f}")

        content_element = ET.SubElement(file_element, "content")
        content_element.text = content

    skipped_element = ET.SubElement(package, "skipped_files")

    for item in selection.skipped_files:
        skipped_file = ET.SubElement(skipped_element, "file")
        skipped_file.set("path", item.path)
        skipped_file.set("estimated_tokens", str(item.estimated_tokens))
        skipped_file.set("reason", item.reason)

    ET.indent(package, space="  ")

    return ET.tostring(
        package,
        encoding="unicode",
        xml_declaration=False,
    )
