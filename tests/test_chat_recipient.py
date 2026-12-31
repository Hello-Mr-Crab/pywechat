"""Offline regression tests for #286. No Windows, clipboard or real key events."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ["src/pyweixin", "Mcp/pyweixin_rpa/pyweixin",
            "Skill/OpenClaw/pyweixin-rpa/scripts/pyweixin",
            "Skill/OtherPlatforms/pyweixin-rpa/scripts/pyweixin"]


def load_methods(folder):
    # Skip import-time Windows setup, but execute the actual search and send paths.
    methods = []
    for filename, owner, names in [
        ("WeChatTools.py", "Navigator", {"search_friend", "open_dialog_window"}),
        ("WeChatAuto.py", "Messages", {"send_messages_to_friend", "send_messages_to_friends"}),
    ]:
        tree = ast.parse((ROOT / folder / filename).read_bytes())
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "_verify_chat_recipient":
                methods.append(node)
            if isinstance(node, ast.ClassDef) and node.name == owner:
                for method in node.body:
                    if isinstance(method, ast.FunctionDef) and method.name in names:
                        method.decorator_list = []
                        methods.append(method)
    return compile(ast.Module(methods, []), folder, "exec")


class RecipientCheck(unittest.TestCase):
    def test_recipient(self):
        for folder in PACKAGES:
            code = load_methods(folder)
            for batch in (False, True):
                cases = ["stale", "missing", "similar", "switched", "long_switched", "correct", "long", "second"]
                if batch:
                    cases.append("next_recipient")
                for case in cases:
                    with self.subTest(folder=folder, batch=batch, case=case):
                        self.check_send(code, batch, case)

    def check_send(self, code, batch, case):
        target = "目标群"
        current = "置顶会话"
        window, edit, result, search, title = [Mock() for _ in range(5)]
        keyboard, settings, clock = Mock(), Mock(), Mock()
        sent = []

        def click_result():
            nonlocal current
            if case == "similar":
                current = target + "2"
            elif case != "stale":
                current = None if case == "missing" else target

        def child_window(**criteria):
            if criteria.get("auto_id") == "edit":
                return edit
            if criteria.get("auto_id") == "header":
                title.exists.return_value = criteria.get("title") == current
                def wait(state, timeout):
                    if not current or criteria.get("title") != current:
                        raise TimeoutError
                    title.window_text.return_value = current
                    return title
                title.wait.side_effect = wait
                return title
            return Mock()

        def hotkey(*keys, **kwargs):
            nonlocal current
            if keys == ("alt", "s"):
                sent.append(current)
                if case == "second":
                    current = "置顶会话"

        def delay(seconds):
            nonlocal current
            if case in ("switched", "long_switched"):
                current = "置顶会话"

        result.click_input.side_effect = click_result
        window.child_window.side_effect = child_window
        window.descendants.return_value = [search]
        keyboard.hotkey.side_effect = hotkey
        clock.sleep.side_effect = delay
        nav = Mock()
        nav.open_weixin.return_value = window
        nav.find_friend_in_SessionList.return_value = (False, window)
        tools = Mock()
        tools.get_search_result.return_value = result
        class RecipientError(Exception):
            pass

        env = dict(Navigator=nav, Tools=tools, WindowSpecification=object,
                   Texts=SimpleNamespace(CurrentChatNameText={"auto_id": "header"}),
                   Edits=SimpleNamespace(CurrentChatEdit={"auto_id": "edit"}),
                   Main_window=SimpleNamespace(Search={}), Lists=SimpleNamespace(SearchResult={}),
                   SideBar=SimpleNamespace(Weixin={}), ListItems=SimpleNamespace(MobileSearchListItem={}),
                   GlobalConfig=SimpleNamespace(is_maximize=False, clear=True, send_delay=0.2,
                                                close_weixin=False, search_pages=5),
                   pyautogui=keyboard, SystemSettings=settings, time=clock,
                   NotFriendError=RecipientError, ChatTimeout=TimeoutError,
                   warn=Mock(), LongTextWarning=Warning)
        exec(code, env)
        nav.search_friend = env["search_friend"]
        nav.open_dialog_window = env["open_dialog_window"]
        messages = ["测" * (2001 if case.startswith("long") else 2000)]
        if case == "second":
            messages.append("第二条")
        blocked = False
        try:
            if case == "next_recipient":
                env["send_messages_to_friends"]([target, "另一群"], [messages, ["私密消息"]])
            elif batch:
                env["send_messages_to_friends"]([target], [messages])
            else:
                env["send_messages_to_friend"](target, messages)
        except RecipientError:
            blocked = True
        self.assertEqual(result.click_input.call_count, 2 if case == "next_recipient" else 1)
        self.assertEqual(sent, [target] if case in ("correct", "long", "second", "next_recipient") else [])
        self.assertEqual(blocked, case not in ("correct", "long"))
        if case in ("stale", "missing", "similar"):
            edit.set_text.assert_not_called()
            edit.click_input.assert_not_called()
            self.assertFalse(settings.mock_calls)
            keyboard.hotkey.assert_not_called()


if __name__ == "__main__":
    unittest.main()
