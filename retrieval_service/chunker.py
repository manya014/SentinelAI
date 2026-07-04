"""Markdown-aware text chunker that preserves document structure."""

import re
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """A single chunk of text with structural metadata."""

    text: str
    heading_context: str = ""  # The heading chain leading to this chunk
    chunk_type: str = "prose"  # "prose", "code", "list"
    source_line_start: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class MarkdownChunker:
    """Splits markdown documents into chunks while preserving structure.

    Key behaviors:
    - Headings are prepended to their content chunks as context
    - Code blocks (``` fenced) are kept atomic — never split mid-block
    - List items are grouped together when possible
    - Horizontal rules (---) serve as natural break points
    - Falls back to character-level splitting for oversized sections
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    def chunk_document(self, text: str) -> List[Chunk]:
        """Split a markdown document into structured chunks."""
        if not text.strip():
            return []

        sections = self._split_into_sections(text)
        chunks: List[Chunk] = []

        for section in sections:
            section_chunks = self._chunk_section(section)
            chunks.extend(section_chunks)

        # Apply overlap by prepending tail of previous chunk
        chunks = self._apply_overlap(chunks)

        return chunks

    def chunk_text(self, text: str) -> List[str]:
        """Convenience method that returns just the chunk texts.

        Each chunk text includes its heading context as a prefix.
        """
        chunks = self.chunk_document(text)
        results = []
        for c in chunks:
            if c.heading_context:
                results.append(f"{c.heading_context}\n{c.text}")
            else:
                results.append(c.text)
        return results

    # ------------------------------------------------------------------
    # Internal: Section splitting
    # ------------------------------------------------------------------

    @dataclass
    class _Section:
        heading: str  # e.g. "## Investigation Steps"
        heading_chain: str  # full hierarchy: "# Runbook > ## Investigation Steps"
        content: str
        line_start: int

    def _split_into_sections(self, text: str) -> List["MarkdownChunker._Section"]:
        """Split markdown by headings into sections."""
        lines = text.split("\n")
        sections: List[MarkdownChunker._Section] = []
        heading_stack: List[tuple] = []  # (level, heading_text)

        current_heading = ""
        current_chain = ""
        current_lines: List[str] = []
        current_start = 0

        for i, line in enumerate(lines):
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)

            if heading_match:
                # Flush previous section
                if current_lines or current_heading:
                    sections.append(
                        self._Section(
                            heading=current_heading,
                            heading_chain=current_chain,
                            content="\n".join(current_lines).strip(),
                            line_start=current_start,
                        )
                    )

                level = len(heading_match.group(1))
                heading_text = heading_match.group(0)  # full "## Heading"

                # Update heading stack
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, heading_text))

                current_heading = heading_text
                current_chain = " > ".join(h[1] for h in heading_stack)
                current_lines = []
                current_start = i
            elif re.match(r"^-{3,}$|^\*{3,}$|^_{3,}$", line.strip()):
                # Horizontal rule — natural break point
                if current_lines:
                    sections.append(
                        self._Section(
                            heading=current_heading,
                            heading_chain=current_chain,
                            content="\n".join(current_lines).strip(),
                            line_start=current_start,
                        )
                    )
                    current_lines = []
                    current_start = i + 1
            else:
                current_lines.append(line)

        # Flush final section
        if current_lines or current_heading:
            sections.append(
                self._Section(
                    heading=current_heading,
                    heading_chain=current_chain,
                    content="\n".join(current_lines).strip(),
                    line_start=current_start,
                )
            )

        return sections

    # ------------------------------------------------------------------
    # Internal: Chunk a single section
    # ------------------------------------------------------------------

    def _chunk_section(self, section: "_Section") -> List[Chunk]:
        """Chunk a single section, respecting code blocks and lists."""
        content = section.content
        if not content:
            return []

        # Extract code blocks as atomic units
        blocks = self._extract_blocks(content)
        chunks: List[Chunk] = []

        for block_text, block_type in blocks:
            if not block_text.strip():
                continue

            if block_type == "code":
                # Code blocks are atomic — keep whole even if oversized
                chunks.append(
                    Chunk(
                        text=block_text.strip(),
                        heading_context=section.heading_chain,
                        chunk_type="code",
                        source_line_start=section.line_start,
                    )
                )
            elif block_type == "list":
                # Try to keep list items together
                list_chunks = self._split_by_size(
                    block_text.strip(), section, "list"
                )
                chunks.extend(list_chunks)
            else:
                # Regular prose
                prose_chunks = self._split_by_size(
                    block_text.strip(), section, "prose"
                )
                chunks.extend(prose_chunks)

        return chunks

    def _extract_blocks(self, content: str) -> List[tuple]:
        """Identify code blocks, list blocks, and prose blocks."""
        blocks: List[tuple] = []  # (text, type)
        lines = content.split("\n")
        current_lines: List[str] = []
        current_type = "prose"
        in_code_block = False

        for line in lines:
            if re.match(r"^```", line):
                if in_code_block:
                    # End of code block
                    current_lines.append(line)
                    blocks.append(("\n".join(current_lines), "code"))
                    current_lines = []
                    current_type = "prose"
                    in_code_block = False
                else:
                    # Start of code block — flush current
                    if current_lines:
                        blocks.append(
                            ("\n".join(current_lines), current_type)
                        )
                    current_lines = [line]
                    current_type = "code"
                    in_code_block = True
            elif in_code_block:
                current_lines.append(line)
            elif re.match(r"^\s*[-*+]\s+|^\s*\d+\.\s+", line):
                # List item
                if current_type != "list" and current_lines:
                    blocks.append(("\n".join(current_lines), current_type))
                    current_lines = []
                current_type = "list"
                current_lines.append(line)
            else:
                if current_type == "list" and current_lines:
                    # Check if this is a continuation line (indented under a list)
                    if line.startswith("  ") or line.startswith("\t"):
                        current_lines.append(line)
                        continue
                    blocks.append(("\n".join(current_lines), "list"))
                    current_lines = []
                    current_type = "prose"
                current_lines.append(line)

        if current_lines:
            blocks.append(("\n".join(current_lines), current_type))

        return blocks

    def _split_by_size(
        self, text: str, section: "_Section", chunk_type: str
    ) -> List[Chunk]:
        """Split text into chunks respecting max size, preferring line breaks."""
        heading_prefix = section.heading_chain
        # Account for heading prefix in size budget
        prefix_len = len(heading_prefix) + 1 if heading_prefix else 0
        effective_size = self.chunk_size - prefix_len

        if effective_size <= 0:
            effective_size = self.chunk_size

        if len(text) <= effective_size:
            return [
                Chunk(
                    text=text,
                    heading_context=heading_prefix,
                    chunk_type=chunk_type,
                    source_line_start=section.line_start,
                )
            ]

        # Split by lines, accumulate up to size
        lines = text.split("\n")
        chunks: List[Chunk] = []
        current: List[str] = []
        current_len = 0

        for line in lines:
            line_len = len(line) + 1  # +1 for newline
            if current_len + line_len > effective_size and current:
                chunks.append(
                    Chunk(
                        text="\n".join(current),
                        heading_context=heading_prefix,
                        chunk_type=chunk_type,
                        source_line_start=section.line_start,
                    )
                )
                current = []
                current_len = 0
            current.append(line)
            current_len += line_len

        if current:
            chunks.append(
                Chunk(
                    text="\n".join(current),
                    heading_context=heading_prefix,
                    chunk_type=chunk_type,
                    source_line_start=section.line_start,
                )
            )

        return chunks

    # ------------------------------------------------------------------
    # Internal: Overlap
    # ------------------------------------------------------------------

    def _apply_overlap(self, chunks: List[Chunk]) -> List[Chunk]:
        """Prepend overlap characters from the previous chunk."""
        if self.chunk_overlap <= 0 or len(chunks) <= 1:
            return chunks

        for i in range(1, len(chunks)):
            prev_text = chunks[i - 1].text
            if len(prev_text) > self.chunk_overlap:
                overlap_text = prev_text[-self.chunk_overlap :]
                # Find a clean break point (newline or space)
                break_pos = overlap_text.find("\n")
                if break_pos == -1:
                    break_pos = overlap_text.find(" ")
                if break_pos > 0:
                    overlap_text = overlap_text[break_pos + 1 :]
                chunks[i].text = f"...{overlap_text}\n{chunks[i].text}"

        return chunks


# Module-level convenience instance
markdown_chunker = MarkdownChunker()
