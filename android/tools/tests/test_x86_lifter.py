import importlib.util
import sys
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "x86_lifter.py"
SPEC = importlib.util.spec_from_file_location("x86_lifter", MODULE)
x86 = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = x86
SPEC.loader.exec_module(x86)


class LifterTests(unittest.TestCase):
    def test_mov_imm_and_ret(self):
        result = x86.lift(bytes.fromhex("b8 78 56 34 12 c3"), 0x401000)
        self.assertIn("s->eax = UINT32_C(0x12345678);", result)
        self.assertIn("return;", result)

    def test_push_pop(self):
        result = x86.lift(bytes.fromhex("50 5b c3"), 0x1000)
        self.assertIn("push32(s, s->eax);", result)
        self.assertIn("s->ebx = pop32(s);", result)

    def test_relative_jump_target(self):
        result = x86.lift(bytes.fromhex("e9 05 00 00 00"), 0x1000)
        self.assertIn("0x0000100A", result)

    def test_unknown_instruction_fails_closed(self):
        with self.assertRaises(x86.LiftError):
            x86.lift(bytes.fromhex("f4"), 0x1234)

    def test_truncated_instruction_fails(self):
        with self.assertRaises(x86.LiftError):
            x86.lift(bytes.fromhex("b8 01 02"), 0x1000)


if __name__ == "__main__":
    unittest.main()
