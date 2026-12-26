import io
from pathlib import Path
import runpy
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
extract_docx = runpy.run_path(str(ROOT / 'template/.claude/scripts/beyin_v3_docx.py'))['extract_docx']
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def document(body):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('word/document.xml',
            f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
    return stream.getvalue()


class DocxSdtCellTest(unittest.TestCase):
    def test_control_cell_keeps_price_in_its_column(self):
        def cell(text):
            return f'<w:tc><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:tc>'

        nested = '<w:tbl><w:tr>' + cell('İç değer') + '</w:tr></w:tbl>'
        for middle, expected, issues in (
            (cell('3'), 'Elma | 3 | 120', ['unsupported_content']),
            ('<w:tc><w:p/></w:tc>', 'Elma |  | 120', ['unsupported_content']),
            (f'<w:tc>{nested}<w:p/></w:tc>', 'Elma |  | 120', ['nested_table', 'unsupported_content']),
        ):
            with self.subTest(middle=middle):
                control = f'<w:sdt><w:sdtContent>{middle}</w:sdtContent></w:sdt>'
                result = extract_docx(document(
                    '<w:tbl><w:tr>' + cell('Elma') + control + cell('120') + '</w:tr></w:tbl>'))
                self.assertEqual(result, {'state': 'partial', 'text': expected, 'issues': issues})


if __name__ == '__main__':
    unittest.main()
