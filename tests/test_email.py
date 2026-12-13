"""Exercise clipboard success and failure paths using Node's built-in VM."""

from pathlib import Path
import shutil
import subprocess
import unittest


NODE = shutil.which('node')
SCRIPT = Path(__file__).resolve().parents[1] / 'assets/js/site.js'
HARNESS = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const mode = process.argv[1];
const email = 'qirunzeng@gmail.com';
let click, modern = 0, legacy = 0, removed = 0, fields = 0;
const button = {
  dataset: {copyEmail: email}, hidden: true,
  addEventListener(name, callback) { assert.equal(name, 'click'); click = callback; },
  focus() {}
};
const status = {hidden: false, textContent: ''};
const contact = {
  querySelector(selector) { return selector === '[data-copy-email]' ? button : status; },
  classList: {add(value) { assert.equal(value, 'profile__email--ready'); }}
};
const document = {
  querySelector(selector) { return selector === '[data-email-contact]' ? contact : null; },
  querySelectorAll() { return []; },
  body: {appendChild(field) { assert.equal(field.value, email); fields++; }},
  createElement(tag) {
    assert.equal(tag, 'textarea');
    return {style: {}, setAttribute() {}, select() {},
      setSelectionRange(start, end) { assert.equal(start, 0); assert.equal(end, email.length); },
      remove() { removed++; }};
  },
  execCommand(command) { legacy++; assert.equal(command, 'copy'); return mode !== 'denied'; }
};
const navigator = {};
if (mode !== 'absent' && mode !== 'unsupported') {
  navigator.clipboard = {async writeText(value) {
    modern++; assert.equal(value, email);
    if (mode !== 'modern') throw new Error('Permission denied');
  }};
}
if (mode === 'unsupported') delete document.execCommand;
vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), {document, navigator});
assert.equal(button.hidden, false);
(async () => {
  await click();
  assert.equal(button.disabled, false);
  assert.equal(status.hidden, false);
  assert.equal(fields, removed);
  assert.ok(status.textContent.includes(email));
  if (mode === 'denied' || mode === 'unsupported') {
    assert.equal(status.textContent, 'Select and copy this address: ' + email);
  } else {
    assert.equal(status.textContent, 'Copied ' + email);
  }
  assert.equal(modern, mode === 'absent' || mode === 'unsupported' ? 0 : 1);
  assert.equal(legacy, mode === 'modern' || mode === 'unsupported' ? 0 : 1);
})().catch(error => { console.error(error); process.exitCode = 1; });
'''


@unittest.skipUnless(NODE, 'Node.js is required for clipboard interaction checks')
class EmailTests(unittest.TestCase):
    def check_copy(self, mode):
        result = subprocess.run([NODE, '-e', HARNESS, mode, str(SCRIPT)],
                                text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_clipboard_api(self):
        self.check_copy('modern')

    def test_permission_denial_falls_back_to_selection(self):
        self.check_copy('fallback')

    def test_missing_clipboard_api(self):
        self.check_copy('absent')

    def test_copy_denial_shows_address_without_claiming_success(self):
        self.check_copy('denied')

    def test_unsupported_browser_shows_manual_copy_address(self):
        self.check_copy('unsupported')
