import re
import unittest

from tests.config import ROOT


class ButtonStyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.styles = (ROOT / "frontend/src/styles.css").read_text(encoding="utf-8")

    def test_shared_button_class_removes_text_decoration(self):
        self.assertRegex(
            self.styles,
            re.compile(r"\.button\s*\{[^}]*text-decoration:\s*none;", re.DOTALL),
        )
        self.assertRegex(
            self.styles,
            re.compile(
                r"\.button:hover,[\s\S]*a\.button:visited\s*\{[^}]*"
                r"text-decoration:\s*none;"
            ),
        )

    def test_button_focus_is_visible_without_changing_plain_links(self):
        self.assertRegex(
            self.styles,
            re.compile(r"\.button:focus-visible\s*\{[^}]*outline:\s*3px", re.DOTALL),
        )
        self.assertNotRegex(
            self.styles,
            re.compile(r"(?:^|})\s*a\s*\{[^}]*text-decoration:\s*none;", re.DOTALL),
        )


if __name__ == "__main__":
    unittest.main()
