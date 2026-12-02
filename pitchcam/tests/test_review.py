import json
from pathlib import Path
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import unittest
from playwright.sync_api import sync_playwright

PAGE = Path(__file__).resolve().parents[1] / "web/review"


class ReviewTest(unittest.TestCase):
    def test_mobile_review_and_export(self):
        server = ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(PAGE)))
        Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            page = browser.new_page(viewport={"width":390,"height":844})
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.locator("#file").set_input_files(PAGE/"sample.review.json")
            page.get_by_role("button",name="Swap",exact=True).click()
            page.get_by_text("Next",exact=True).click()
            page.get_by_text("Keep",exact=True).click()
            page.get_by_text("Previous").click()
            self.assertEqual(page.locator("#swap").get_attribute("aria-pressed"),"true")
            with page.expect_download() as download:
                page.get_by_text("Export decisions").click()
            rows = json.loads(download.value.path().read_text())["decisions"]
            self.assertEqual([(r["frame"],r["decision"]) for r in rows],[(45,"swap"),(92,"keep")])
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            browser.close()
