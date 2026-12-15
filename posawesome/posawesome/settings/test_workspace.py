import json
import unittest
from unittest.mock import Mock, patch

from posawesome.patches import add_settings_center_to_workspace as upgrade


class TestWorkspaceUpgrade(unittest.TestCase):
    @patch.object(upgrade, "frappe")
    def test_preserves_custom_blocks_and_repairs_each_half_once(self, api):
        custom = {"type": "card", "id": "custom", "data": {"card_name": "Custom"}}
        app = {"type": "shortcut", "data": {"shortcut_name": "POS Awesome App"}}
        shortcut = {"type": "shortcut", "data": {"shortcut_name": upgrade.LABEL}}
        for has_row, has_block in [(False, False), (True, False), (False, True), (True, True)]:
            with self.subTest(row=has_row, block=has_block):
                api.reset_mock()
                doc = Mock()
                doc.content = json.dumps([app, shortcut, custom] if has_block else [app, custom])
                doc.shortcuts = [Mock(type="Page", label="POS Awesome App")]
                if has_row:
                    doc.shortcuts.append(Mock(type="URL", url=upgrade.URL, label=upgrade.LABEL))

                def append(field, values):
                    row = Mock(**values)
                    doc.shortcuts.append(row)
                    return row

                def update(dt, name, field, value, **kwargs):
                    doc.content = value

                doc.append.side_effect = append
                api.db.set_value.side_effect = update
                api.get_doc.return_value = doc
                upgrade.execute()
                upgrade.execute()
                self.assertEqual(doc.append.call_count, int(not has_row))
                self.assertEqual(api.db.set_value.call_count, int(not has_block))
                blocks = json.loads(doc.content)
                self.assertEqual([blocks[0], blocks[2]], [app, custom])
                self.assertEqual(blocks[1]["data"]["shortcut_name"], upgrade.LABEL)
                doc.save.assert_not_called()
