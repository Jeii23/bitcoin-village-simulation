"""Owned per-test scratch directories; evidence collection is optional and in memory."""
from pathlib import Path
import tempfile
import unittest

ARTIFACTS={}
ORDER_CHILD=False
CACHE_CHILD=False
COLLECT=False


class TemporaryEvidenceCase(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.evidence=Path(scratch.name)
        def finish():
            try:
                if COLLECT:
                    for p in self.evidence.iterdir():
                        if p.is_file():ARTIFACTS[p.name]=p.read_bytes()
            finally:scratch.cleanup()
        self.addCleanup(finish)


def normative_text(text):
    """Candidate status is operator context; clause provenance does not alter grammar."""
    import re
    text=re.sub(r' ?<!-- Provenance: [^>]+ -->','',text)
    return '\n'.join(line for line in text.splitlines() if line and not line.startswith('Status:'))
