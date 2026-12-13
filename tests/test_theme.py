"""Exercise the early theme selection and the interactive toggle together."""

from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js is required for theme checks")
class ThemeTests(unittest.TestCase):
    def test_system_preference_manual_override_and_blocked_storage(self):
        result = subprocess.run([NODE, "-e", r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const init = fs.readFileSync('_layouts/default.html', 'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const site = fs.readFileSync('assets/js/site.js', 'utf8');
for (const blocked of [false, true]) {
  const root = {dataset: {}};
  const button = {
    hidden: true,
    setAttribute(key, value) { this[key] = value; },
    addEventListener(event, handler) { this[event] = handler; }
  };
  const media = {matches: true, addEventListener: button.addEventListener};
  const localStorage = blocked ? new Proxy({}, {get() { throw Error('Storage blocked'); }}) : {
    getItem(key) { return this[key]; },
    setItem(key, value) { this[key] = value; },
    removeItem(key) { delete this[key]; }
  };
  const document = {
    documentElement: root,
    querySelector(selector) { return selector === '.theme-toggle' ? button : null; },
    querySelectorAll() { return []; }
  };
  const context = vm.createContext({document, localStorage, window: {matchMedia: () => media}});
  vm.runInContext(init, context);
  assert.equal(root.dataset.theme, 'dark');
  vm.runInContext(site, context);
  assert.equal(button.hidden, false);
  assert.equal(button['aria-label'], 'Switch to light theme');
  media.matches = false;
  media.change();
  assert.equal(root.dataset.theme, 'light');
  button.click();
  assert.equal(root.dataset.theme, 'dark');
  if (!blocked) assert.equal(localStorage.getItem('qz-theme'), 'dark');
  media.matches = true;
  media.change();
  media.matches = false;
  media.change();
  assert.equal(root.dataset.theme, 'dark');
  button.click();
  if (!blocked) assert.equal(localStorage.getItem('qz-theme'), undefined);
  media.matches = true;
  media.change();
  assert.equal(root.dataset.theme, 'dark');
}
"""], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
