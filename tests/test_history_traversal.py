"""Run the actual traversal without importing the Windows UI backend."""
import ast
import unittest
from itertools import chain, cycle
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


def item(uid, kind, text="", name=""):
    return SimpleNamespace(element_info=SimpleNamespace(runtime_id=(uid,), control_type=kind),
                           class_name=lambda: name, window_text=lambda: text)


SYSTEM = item(1, "ListItem", name="mmui::ChatItemView")
OTHER = item(2, "Text")
PAIR = [item(3, "Button", "A"), item(4, "ListItem", "hello", "mmui::ChatTextItemView")]
ROW = ("hello", "A", "mmui::ChatTextItemView")


class HistoryTraversal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "src/pyweixin/utils.py"
        tree = ast.parse(path.read_bytes())
        func, = [n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name == "traverse_chatHistoryList"]
        cls.code = compile(ast.Module([func], []), str(path), "exec")

    def run_history(self, tail, prefix=(), number=2, step=0.1):
        window, keyboard, clock = Mock(), Mock(), Mock()
        stream = chain(prefix, cycle(tail))
        reads = 0

        def focus():
            nonlocal reads
            reads += 1
            if reads > 128:
                self.fail("traversal still reading focus after 128 reads")
            return next(stream)

        clock.monotonic.side_effect = lambda: reads * step
        env = dict(WindowSpecification=object, Tools=Mock(), pyautogui=keyboard,
                   Lists=SimpleNamespace(ChatHistoryList={}), time=clock,
                   get_focused_element=focus)
        exec(self.code, env)
        result = env["traverse_chatHistoryList"](window, number)
        window.child_window.return_value.type_keys.assert_called_once_with("{HOME}")
        return result

    def test_only_system(self):
        self.assertEqual(self.run_history([SYSTEM]), [])

    def test_alternating_controls(self):
        self.assertEqual(self.run_history([OTHER, item(5, "Text")]), [])

    def test_missing_focus(self):
        self.assertEqual(self.run_history([None]), [])

    def test_keep_completed_rows(self):
        self.assertEqual(self.run_history([SYSTEM], PAIR), [ROW])

    def test_missing_body(self):
        self.assertEqual(self.run_history([None], PAIR + [item(6, "Button", "B")]), [ROW])

    def test_focus_recovers(self):
        self.assertEqual(self.run_history(PAIR, [None, SYSTEM], number=1), [ROW])

    def test_progress_resets_timeout(self):
        # More than five seconds overall, but only short gaps between complete rows.
        second = [item(7, "Button", "B"), item(8, "ListItem", "bye", "mmui::ChatTextItemView")]
        self.assertEqual(self.run_history([SYSTEM], [SYSTEM] + PAIR + [SYSTEM] + second, step=1.4),
                         [ROW, ("bye", "B", "mmui::ChatTextItemView")])

    def test_delayed_system_transition(self):
        self.assertEqual(self.run_history(PAIR, [SYSTEM] * 4, number=1), [ROW])

    def test_delayed_body(self):
        self.assertEqual(self.run_history([PAIR[1]], [PAIR[0], None], number=1), [ROW])

    def test_bottom(self):
        self.assertEqual(self.run_history([OTHER], PAIR), [ROW])


if __name__ == "__main__":
    unittest.main()
