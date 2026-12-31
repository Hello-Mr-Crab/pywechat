"""Offline regression test for #287. Run from the repository root."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

FILES = [Path(p) / "WeChatTools.py" for p in (
    "src/pyweixin", "Mcp/pyweixin_rpa/pyweixin",
    "Skill/OpenClaw/pyweixin-rpa/scripts/pyweixin",
    "Skill/OtherPlatforms/pyweixin-rpa/scripts/pyweixin",
)]


class HistorySelection(unittest.TestCase):
    def test_selection(self):
        for path in FILES:
            # Isolate the actual method without importing the Windows UI backend.
            tree = ast.parse(path.read_bytes())
            methods = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                       and n.name in ("activate_chatHistoryList", "select_chatHistoryList")]
            for method in methods:
                method.decorator_list = []
                method.returns = method.args.args[0].annotation = None
            code = compile(ast.Module(methods, []), str(path), "exec")
            for states, success in [
                ("empty", False), ("blur", False), ("system", False),
                ("system system2", False), ("message", True), ("missing_checkbox", False),
                ("empty blur system message", True), ("system system message", True)
            ]:
                with self.subTest(path=path, states=states):
                    self.check_selection(code, states.split(), success)

    def check_selection(self, code, states, success):
        window, menu, history, checkbox = Mock(), Mock(), Mock(), Mock()
        window.child_window.side_effect = [menu, history]
        mouse, keyboard, clock = Mock(), Mock(), Mock()
        reads = 0

        def children(control_type=None):
            nonlocal reads
            if control_type is None:
                return [] if states[0] == "empty" else [Mock()]
            if control_type == "CheckBox":
                return [checkbox] if menu.click_input.called and states[0] != "missing_checkbox" else []
            state = states[reads % len(states)]
            reads += 1
            if reads > 128:
                self.fail("still scanning after 128 reads")
            if state == "empty":
                return []
            item = Mock()
            item.has_keyboard_focus.return_value = state != "blur"
            item.element_info.runtime_id = (state,)
            item.class_name.return_value = ("mmui::ChatItemView" if state.startswith("system")
                                            else "mmui::ChatBubbleItemView")
            return [item]

        history.children.side_effect = children
        clock.monotonic.side_effect = lambda: reads * 0.05
        env = dict(Tools=Mock(), Lists=SimpleNamespace(ChatHistoryList={}),
                   MenuItems=SimpleNamespace(SelectMenuItem={}), time=clock,
                   mouse=mouse, pyautogui=keyboard, MousePos=Mock(), ClickPos=Mock())
        exec(code, env)
        env["Tools"].activate_chatHistoryList = env["activate_chatHistoryList"]
        result = env["select_chatHistoryList"](window)
        self.assertIs(result, checkbox if success else None)
        for action in (mouse.right_click, menu.click_input, mouse.click):
            self.assertEqual(action.call_count, int(success or states[0] == "missing_checkbox"))
        downs = sum(c.args == ("{DOWN}",) for c in history.type_keys.call_args_list)
        downs += sum(c.args == ("down",) for c in keyboard.press.call_args_list)
        if states in (["empty"], ["message"]):
            self.assertEqual(downs, 0)
        if states in (["system"], ["blur"], ["system", "system", "message"]):
            self.assertEqual(downs, 1)


if __name__ == "__main__":
    unittest.main()
