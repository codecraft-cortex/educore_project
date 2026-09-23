"""
Helpers PDF — fusion multi-documents.

Préfère pypdf si installé, sinon pdfunite/ghostscript (souvent présents sur Linux).
"""
from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
from pathlib import Path


def merge_pdf_bytes(chunks: list[bytes]) -> bytes:
    """Fusionne plusieurs PDF (bytes) en un seul document, dans l'ordre donné."""
    chunks = [c for c in chunks if c]
    if not chunks:
        raise ValueError('No PDF chunks to merge')
    if len(chunks) == 1:
        return chunks[0]

    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        return _merge_with_system_tools(chunks)

    writer = PdfWriter()
    for raw in chunks:
        reader = PdfReader(io.BytesIO(raw))
        for page in reader.pages:
            writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def _merge_with_system_tools(chunks: list[bytes]) -> bytes:
    pdfunite = shutil.which('pdfunite')
    gs = shutil.which('gs') or shutil.which('ghostscript')
    if not pdfunite and not gs:
        raise RuntimeError(
            'Impossible de fusionner les PDF : installez pypdf '
            '(pip install pypdf) ou pdfunite (poppler-utils).'
        )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        inputs = []
        for i, raw in enumerate(chunks):
            p = tmp_path / f'in_{i:04d}.pdf'
            p.write_bytes(raw)
            inputs.append(str(p))
        out = tmp_path / 'out.pdf'

        if pdfunite:
            subprocess.run(
                [pdfunite, *inputs, str(out)],
                check=True,
                capture_output=True,
            )
        else:
            subprocess.run(
                [
                    gs, '-dBATCH', '-dNOPAUSE', '-q',
                    '-sDEVICE=pdfwrite',
                    f'-sOutputFile={out}',
                    *inputs,
                ],
                check=True,
                capture_output=True,
            )
        return out.read_bytes()
