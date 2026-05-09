"""
Document Parser for extracting text from rich documents (PDF, DOCX, XLSX, PPTX, HTML, etc).
"""
from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

log = logging.getLogger(__name__)

class DocumentParser:
    """Extracts text from various document formats."""

    @staticmethod
    def extract_text(file_path: Path) -> str:
        """Extract text based on the file extension.

        Args:
            file_path: Absolute path to the document file.

        Returns:
            Extracted text as a string, or empty string if extraction fails.
        """
        if not file_path.exists() or not file_path.is_file():
            return ""

        ext = file_path.suffix.lower()

        try:
            if ext == ".pdf":
                return DocumentParser._parse_pdf(file_path)
            elif ext == ".docx":
                return DocumentParser._parse_docx(file_path)
            elif ext == ".xlsx":
                return DocumentParser._parse_xlsx(file_path)
            elif ext == ".pptx":
                return DocumentParser._parse_pptx(file_path)
            elif ext == ".csv":
                return DocumentParser._parse_csv(file_path)
            elif ext == ".json":
                return DocumentParser._parse_json(file_path)
            elif ext in (".html", ".htm", ".xml"):
                return DocumentParser._parse_html_xml(file_path)
            elif ext in (".md", ".txt"):
                return file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            log.debug("Failed to parse %s: %s", file_path, e)

        return ""

    @staticmethod
    def _parse_pdf(file_path: Path) -> str:
        try:
            import PyPDF2
        except ImportError:
            log.debug("PyPDF2 not installed. Cannot parse %s", file_path)
            return ""
        text = []
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        return "\n".join(text)

    @staticmethod
    def _parse_docx(file_path: Path) -> str:
        try:
            import docx
        except ImportError:
            log.debug("python-docx not installed. Cannot parse %s", file_path)
            return ""
        doc = docx.Document(file_path)
        return "\n".join([p.text for p in doc.paragraphs])

    @staticmethod
    def _parse_xlsx(file_path: Path) -> str:
        try:
            import openpyxl
        except ImportError:
            log.debug("openpyxl not installed. Cannot parse %s", file_path)
            return ""

        # data_only=True evaluates formulas to values
        wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
        text = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                # Filter out None and empty strings, cast to str
                row_str = " ".join(str(cell) for cell in row if cell is not None and str(cell).strip())
                if row_str:
                    text.append(row_str)
        return "\n".join(text)

    @staticmethod
    def _parse_pptx(file_path: Path) -> str:
        try:
            from pptx import Presentation
        except ImportError:
            log.debug("python-pptx not installed. Cannot parse %s", file_path)
            return ""

        prs = Presentation(file_path)
        text = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text.append(shape.text)
        return "\n".join(text)

    @staticmethod
    def _parse_csv(file_path: Path) -> str:
        text = []
        with open(file_path, encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            for row in reader:
                row_str = " ".join(str(cell) for cell in row if str(cell).strip())
                if row_str:
                    text.append(row_str)
        return "\n".join(text)

    @staticmethod
    def _parse_json(file_path: Path) -> str:
        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)
                return json.dumps(data, indent=2)
        except json.JSONDecodeError:
            return file_path.read_text(encoding="utf-8", errors="ignore")

    @staticmethod
    def _parse_html_xml(file_path: Path) -> str:
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            log.debug("beautifulsoup4 not installed. Cannot parse %s", file_path)
            return file_path.read_text(encoding="utf-8", errors="ignore")

        content = file_path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(content, "html.parser" if file_path.suffix.lower() in (".html", ".htm") else "xml")
        return soup.get_text(separator=" ", strip=True)
