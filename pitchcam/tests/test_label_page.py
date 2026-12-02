import json
from pathlib import Path
import tempfile
import unittest
from playwright.sync_api import sync_playwright
class LabelPageTest(unittest.TestCase):
 def test_export_and_zoom(self):
  with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
   browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
   page=browser.new_page(viewport={"width":390,"height":844})
   page.set_content((Path(__file__).parents[1]/"web/label/index.html").read_text())
   queue=Path(tmp)/"queue.json";queue.write_text('{"fps":25,"frames":[{"frame":0,"guess":[50,50]}]}')
   page.locator("#queue").set_input_files(queue)
   page.wait_for_timeout(100)
   page.locator("canvas").click(position={"x":100,"y":100})
   with page.expect_download() as downloaded:
    page.locator("#export").click()
   data=json.loads(downloaded.value.path().read_text())
   self.assertEqual(len(data["frames"]),1)
   browser.close()
