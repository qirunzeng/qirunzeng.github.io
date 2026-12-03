"""Check that the homepage and sidebar share the same progressive QR dialog."""

from pathlib import Path
import shutil
import subprocess
import unittest

NODE = shutil.which('node')
SCRIPT = Path(__file__).resolve().parents[1] / 'assets/js/site.js'


@unittest.skipUnless(NODE, 'Node.js is required for dialog interaction checks')
class WeChatTests(unittest.TestCase):
    def test_both_triggers_and_unsupported_browser_fallback(self):
        result = subprocess.run([NODE, '-e', r'''
const assert = require('node:assert/strict');
const vm = require('node:vm');
const source = require('node:fs').readFileSync(process.argv[1], 'utf8');
for (const supported of [true, false]) {
  let opens = 0, prevented = 0;
  const links = [0, 1].map(() => ({attrs: {},
    setAttribute(key, value) { this.attrs[key] = value; },
    addEventListener(name, handler) { this[name] = handler; }}));
  const dialog = {id: 'wechat-dialog', addEventListener() {}};
  if (supported) dialog.showModal = () => { opens++; };
  const document = {
    querySelector(selector) { return selector === '#wechat-dialog' ? dialog : null; },
    querySelectorAll(selector) { return selector === '[data-wechat-open]' ? links : []; }
  };
  vm.runInNewContext(source, {document});
  for (const link of links) {
    if (supported) {
      assert.equal(link.attrs['aria-controls'], dialog.id);
      assert.equal(link.attrs['aria-haspopup'], 'dialog');
      link.click({preventDefault() { prevented++; }});
      link.click({ctrlKey: true, preventDefault() { throw Error('Modified link must stay native'); }});
    } else {
      assert.equal(link.click, undefined);
    }
  }
  assert.equal(opens, supported ? 2 : 0);
  assert.equal(prevented, supported ? 2 : 0);
}
''', str(SCRIPT)], text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
