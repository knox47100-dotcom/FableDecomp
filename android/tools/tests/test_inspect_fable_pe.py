"""Regression tests for the dependency-free PE inspector."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "android" / "tools" / "inspect_fable_pe.py"
SPEC = importlib.util.spec_from_file_location("inspect_fable_pe", MODULE)
pe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pe)


class PEInspectorTests(unittest.TestCase):
    def test_rejects_non_pe_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "not-a-game.exe"
            path.write_bytes(b"not a PE executable")
            with self.assertRaises(pe.PEError):
                pe.inspect(path)

    def test_rejects_truncated_dos_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.exe"
            path.write_bytes(b"MZ")
            with self.assertRaises(pe.PEError):
                pe.inspect(path)

    def test_checked_integer_reads(self):
        with self.assertRaises(pe.PEError):
            pe.u16(b"\\x00", 0)
        with self.assertRaises(pe.PEError):
            pe.u32(b"\\x00\\x00", 0)


if __name__ == "__main__":
    unittest.main()
