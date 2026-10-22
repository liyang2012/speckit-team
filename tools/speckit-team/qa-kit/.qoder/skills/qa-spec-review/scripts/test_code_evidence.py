from pathlib import Path
import tempfile
import unittest
from capture_code_evidence import capture


class CodeEvidenceTests(unittest.TestCase):
    def test_exact_lines_hash_and_no_deployment_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); path=root/'source.py';path.write_text('one\ntwo\nthree\n')
            result=capture(root,path,2,3)
            self.assertEqual([x['text'] for x in result['lines']],['two','three'])
            self.assertEqual(len(result['sha256']),64)
            self.assertFalse(result['deployment_verified'])

    def test_outside_or_symlink_escape_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); allowed=root/'allowed';allowed.mkdir()
            outside=root/'outside';outside.write_text('secret')
            link=allowed/'link';link.symlink_to(outside)
            for path in (outside,link):
                with self.assertRaises(ValueError):capture(allowed,path,1,1)

    def test_developer_document_is_not_labelled_as_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'plan.md';path.write_text('a\nb')
            self.assertEqual(capture(root,path,1,1,kind='developer_document')['evidence_kind'],'developer_document')
            with self.assertRaises(ValueError):capture(root,path,1,99)


if __name__=='__main__':unittest.main()
