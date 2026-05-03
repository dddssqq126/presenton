import os
import posixpath
import re
import uuid
import zipfile
from pathlib import Path
from typing import Dict, List
from xml.etree import ElementTree


SUPPORTED_PRESENTATION_IMAGE_EXTENSIONS = {
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".tif",
    ".tiff",
    ".webp",
}

PPTX_EXTENSIONS = {".pptx", ".pptm"}
ODP_EXTENSIONS = {".odp"}
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELATIONSHIP_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
SOURCE_IMAGE_LINE_PATTERN = re.compile(
    r"Slide\s+(\d+)\s+image\s+\d+:\s+!\[[^\]]*]\(([^)]+)\)",
    re.IGNORECASE,
)


def extract_presentation_images_to_app_data(
    file_path: str,
    output_directory: str,
) -> List[List[str]]:
    """Extract embedded presentation images and return /app_data URLs grouped by slide."""
    extension = Path(file_path).suffix.lower()
    if extension in PPTX_EXTENSIONS:
        return _extract_pptx_images(file_path, output_directory)
    if extension in ODP_EXTENSIONS:
        return _extract_odp_images(file_path, output_directory)
    return []


def append_source_image_markdown(document: str, image_urls_by_slide: List[List[str]]) -> str:
    if not any(image_urls_by_slide):
        return document

    lines = ["", "", "## Source presentation images"]
    for slide_index, image_urls in enumerate(image_urls_by_slide, start=1):
        for image_index, image_url in enumerate(image_urls, start=1):
            lines.append(
                f"Slide {slide_index} image {image_index}: "
                f"![Source slide {slide_index} image {image_index}]({image_url})"
            )

    return f"{document.rstrip()}{os.linesep.join(lines)}"


def append_source_images_to_outlines(outlines, image_urls_by_slide: List[List[str]]):
    if not image_urls_by_slide or not getattr(outlines, "slides", None):
        return outlines

    distributed = _distribute_images_to_slide_count(
        image_urls_by_slide,
        len(outlines.slides),
    )

    for index, image_urls in enumerate(distributed):
        if not image_urls:
            continue
        existing_content = outlines.slides[index].content or ""
        existing_urls = list(getattr(outlines.slides[index], "source_image_urls", []) or [])
        new_urls = [
            url
            for url in image_urls
            if url not in existing_urls and url not in existing_content
        ]
        if not new_urls:
            continue

        outlines.slides[index].source_image_urls = existing_urls + new_urls
        if not getattr(outlines.slides[index], "selected_image_url", None):
            outlines.slides[index].selected_image_url = outlines.slides[
                index
            ].source_image_urls[0]

    return outlines


def extract_source_images_from_documents(documents: List[str]) -> List[List[str]]:
    images_by_slide: List[List[str]] = []

    for document in documents:
        for match in SOURCE_IMAGE_LINE_PATTERN.finditer(document or ""):
            slide_index = int(match.group(1)) - 1
            image_url = match.group(2).strip()
            if not image_url:
                continue
            while len(images_by_slide) <= slide_index:
                images_by_slide.append([])
            if image_url not in images_by_slide[slide_index]:
                images_by_slide[slide_index].append(image_url)

    return images_by_slide


def apply_source_image_layout_mapping(
    presentation_structure,
    presentation_layout,
    image_urls_for_slides: List[List[str]],
):
    image_layout_indices = [
        index
        for index, slide_layout in enumerate(getattr(presentation_layout, "slides", []))
        if _layout_has_image_slot(slide_layout)
        and "table of contents" not in _layout_text(slide_layout).lower()
    ]
    if not image_layout_indices:
        return presentation_structure

    for slide_index, image_urls in enumerate(image_urls_for_slides):
        if not image_urls or slide_index >= len(presentation_structure.slides):
            continue

        current_layout_index = presentation_structure.slides[slide_index]
        if (
            0 <= current_layout_index < len(presentation_layout.slides)
            and _layout_has_image_slot(presentation_layout.slides[current_layout_index])
        ):
            continue

        presentation_structure.slides[slide_index] = image_layout_indices[
            slide_index % len(image_layout_indices)
        ]

    return presentation_structure


def _layout_has_image_slot(slide_layout) -> bool:
    return _contains_image_key(getattr(slide_layout, "json_schema", None))


def _contains_image_key(value) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized_key = str(key).lower()
            if normalized_key in {
                "__image_url__",
                "__image_prompt__",
                "image_url",
                "image_prompt",
            }:
                return True
            if _contains_image_key(child):
                return True
    elif isinstance(value, list):
        return any(_contains_image_key(item) for item in value)
    return False


def _layout_text(slide_layout) -> str:
    return " ".join(
        str(part or "")
        for part in (
            getattr(slide_layout, "id", ""),
            getattr(slide_layout, "name", ""),
            getattr(slide_layout, "description", ""),
        )
    )


def _distribute_images_to_slide_count(
    image_urls_by_slide: List[List[str]],
    slide_count: int,
) -> List[List[str]]:
    if slide_count <= 0:
        return []

    distributed: List[List[str]] = [[] for _ in range(slide_count)]
    for source_index, image_urls in enumerate(image_urls_by_slide):
        if not image_urls:
            continue
        target_index = min(source_index, slide_count - 1)
        distributed[target_index].extend(image_urls)
    return distributed


def _extract_pptx_images(file_path: str, output_directory: str) -> List[List[str]]:
    os.makedirs(output_directory, exist_ok=True)

    with zipfile.ZipFile(file_path, "r") as archive:
        slide_names = sorted(
            (
                name
                for name in archive.namelist()
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)
            ),
            key=_slide_number,
        )
        if not slide_names:
            return []

        extracted_by_source: Dict[str, str] = {}
        images_by_slide: List[List[str]] = []

        for slide_name in slide_names:
            rels = _read_slide_relationships(archive, slide_name)
            source_paths = _read_slide_image_sources(archive, slide_name, rels)
            image_urls: List[str] = []

            for source_path in source_paths:
                image_url = _copy_zip_image(
                    archive,
                    source_path,
                    output_directory,
                    extracted_by_source,
                )
                if image_url and image_url not in image_urls:
                    image_urls.append(image_url)

            images_by_slide.append(image_urls)

    return images_by_slide


def _extract_odp_images(file_path: str, output_directory: str) -> List[List[str]]:
    os.makedirs(output_directory, exist_ok=True)

    with zipfile.ZipFile(file_path, "r") as archive:
        image_members = [
            name
            for name in archive.namelist()
            if name.startswith("Pictures/")
            and Path(name).suffix.lower() in SUPPORTED_PRESENTATION_IMAGE_EXTENSIONS
        ]
        extracted_by_source: Dict[str, str] = {}
        image_urls = [
            image_url
            for image_url in (
                _copy_zip_image(archive, name, output_directory, extracted_by_source)
                for name in image_members
            )
            if image_url
        ]

    return [image_urls] if image_urls else []


def _read_slide_relationships(
    archive: zipfile.ZipFile,
    slide_name: str,
) -> Dict[str, str]:
    rels_name = _slide_relationship_name(slide_name)
    if rels_name not in archive.namelist():
        return {}

    try:
        root = ElementTree.fromstring(archive.read(rels_name))
    except ElementTree.ParseError:
        return {}

    rels: Dict[str, str] = {}
    slide_directory = posixpath.dirname(slide_name)
    for relationship in root.findall(f"{{{RELATIONSHIP_NS}}}Relationship"):
        rel_id = relationship.attrib.get("Id")
        target = relationship.attrib.get("Target", "")
        if not rel_id or not target:
            continue
        if relationship.attrib.get("TargetMode") == "External":
            continue
        normalized = posixpath.normpath(posixpath.join(slide_directory, target))
        rels[rel_id] = normalized
    return rels


def _read_slide_image_sources(
    archive: zipfile.ZipFile,
    slide_name: str,
    rels: Dict[str, str],
) -> List[str]:
    try:
        root = ElementTree.fromstring(archive.read(slide_name))
    except ElementTree.ParseError:
        return _relationship_image_sources(rels)

    image_sources: List[str] = []
    for element in root.iter():
        rel_id = (
            element.attrib.get(f"{{{REL_NS}}}embed")
            or element.attrib.get(f"{{{REL_NS}}}link")
            or element.attrib.get(f"{{{REL_NS}}}id")
        )
        if not rel_id:
            continue
        source = rels.get(rel_id)
        if _is_supported_zip_image(source) and source not in image_sources:
            image_sources.append(source)

    if image_sources:
        return image_sources
    return _relationship_image_sources(rels)


def _relationship_image_sources(rels: Dict[str, str]) -> List[str]:
    sources: List[str] = []
    for source in rels.values():
        if _is_supported_zip_image(source) and source not in sources:
            sources.append(source)
    return sources


def _copy_zip_image(
    archive: zipfile.ZipFile,
    source_path: str,
    output_directory: str,
    extracted_by_source: Dict[str, str],
) -> str:
    if not _is_supported_zip_image(source_path) or source_path not in archive.namelist():
        return ""

    if source_path in extracted_by_source:
        return extracted_by_source[source_path]

    suffix = Path(source_path).suffix.lower()
    filename = f"{uuid.uuid4()}{suffix}"
    output_path = os.path.join(output_directory, filename)

    with archive.open(source_path) as source_file, open(output_path, "wb") as output_file:
        output_file.write(source_file.read())

    image_url = f"/app_data/images/{filename}"
    extracted_by_source[source_path] = image_url
    return image_url


def _is_supported_zip_image(source_path: str | None) -> bool:
    return bool(
        source_path
        and Path(source_path).suffix.lower() in SUPPORTED_PRESENTATION_IMAGE_EXTENSIONS
    )


def _slide_relationship_name(slide_name: str) -> str:
    slide_directory = posixpath.dirname(slide_name)
    slide_file = posixpath.basename(slide_name)
    return posixpath.join(slide_directory, "_rels", f"{slide_file}.rels")


def _slide_number(slide_name: str) -> int:
    match = re.search(r"slide(\d+)\.xml$", slide_name)
    return int(match.group(1)) if match else 0
