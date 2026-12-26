# Document this module or function without affecting the business logic.
"""Optional UI check. Install Playwright and Chromium before running."""

# Load os, sys, tempfile, subprocess, time, httpx for the operations in this module.
import os, sys, tempfile, subprocess, time, httpx
# Import sync_playwright from playwright.sync_api for use by this module.
from playwright.sync_api import sync_playwright

# Set base to 'http://127.0.0.1:8765'.
base = "http://127.0.0.1:8765"
# Open tempfile.TemporaryDirectory(), sync_playwright() and clean it up on exit.
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    # Set server to subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--port', '8765', '--log-level', 'warning'], env=dict(os.environ, DB_….
    server = subprocess.Popen(
        # Continue: Set server to subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--port', '8765', '--log-level', 'warning'], env=dict(os.environ, DB_….
        [
            # Supply sys.executable as part of the expression above.
            sys.executable,
            # Supply '-m' as part of the expression above.
            "-m",
            # Supply 'uvicorn' as part of the expression above.
            "uvicorn",
            # Supply 'main:app' as part of the expression above.
            "main:app",
            # Supply '--port' as part of the expression above.
            "--port",
            # Supply '8765' as part of the expression above.
            "8765",
            # Supply '--log-level' as part of the expression above.
            "--log-level",
            # Supply 'warning' as part of the expression above.
            "warning",
        # Close the multiline expression begun above.
        ],
        # Supply dict as part of the expression above.
        env=dict(
            # Supply os.environ as part of the expression above.
            os.environ,
            # Supply DB_FILE=folder + '/demo.db' as part of the expression above.
            DB_FILE=folder + "/demo.db",
            # Supply DATABASE_URL='' as part of the expression above.
            DATABASE_URL="",
            # Supply ENABLE_EVAL='true' as part of the expression above.
            ENABLE_EVAL="true",
            # Supply WEBHOOK_SECRET='sandbox' as part of the expression above.
            WEBHOOK_SECRET="sandbox",
        # Close the multiline expression begun above.
        ),
    # Close the multiline expression begun above.
    )
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Iterate over range(60), binding each item to _.
        for _ in range(60):
            # Enter this branch only if server.poll() is not None is true.
            if server.poll() is not None:
                # Stop this path by raising RuntimeError('Port 8765 unavailable').
                raise RuntimeError("Port 8765 unavailable")
            # Protect the following operations so failures reach the explicit exception or cleanup branch.
            try:
                # Enter this branch only if httpx.get(base + '/health', trust_env=False).is_success is true.
                if httpx.get(base + "/health", trust_env=False).is_success:
                    # Stop the nearest loop once the current outcome is known.
                    break
            # Handle httpx.HTTPError errors without proceeding as if the operation succeeded.
            except httpx.HTTPError:
                # Pause the test/polling loop for 0.1 seconds.
                time.sleep(0.1)
        # Set browser to pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'), args=['--disable-gpu']).
        browser = pw.chromium.launch(
            # Supply executable_path=os.getenv('CHROME_BIN') as part of the expression above.
            executable_path=os.getenv("CHROME_BIN"), args=["--disable-gpu"]
        # Close the multiline expression begun above.
        )
        # Set page to browser.new_page().
        page = browser.new_page()
        # Set errors to [].
        errors = []
        # Execute page.on('pageerror', lambda e: errors.append(str(e))).
        page.on("pageerror", lambda e: errors.append(str(e)))
        # Execute page.goto(base).
        page.goto(base)
        # Execute page.click('#go').
        page.click("#go")
        # Execute page.wait_for_function("document.querySelector('#state').textContent==='Out for delivery'").
        page.wait_for_function(
            # Supply "document.querySelector('#state').textContent==='Out for delivery'" as part of the expression above.
            "document.querySelector('#state').textContent==='Out for delivery'"
        # Close the multiline expression begun above.
        )
        # Execute page.locator('.ask').first.click().
        page.locator(".ask").first.click()
        # Execute page.wait_for_function("document.querySelector('#answer').textContent.includes('PICKED_UP')").
        page.wait_for_function(
            # Supply "document.querySelector('#answer').textContent.includes('PICKED_UP')" as part of the expression above.
            "document.querySelector('#answer').textContent.includes('PICKED_UP')"
        # Close the multiline expression begun above.
        )
        # Execute page.wait_for_function("document.querySelector('#state').textContent==='Delivered'").
        page.wait_for_function(
            # Supply "document.querySelector('#state').textContent==='Delivered'" as part of the expression above.
            "document.querySelector('#state').textContent==='Delivered'"
        # Close the multiline expression begun above.
        )
        # Execute page.locator('#replay-refresh').click().
        page.locator("#replay-refresh").click()
        # Execute page.wait_for_function("document.querySelector('#history-list').textContent.includes('Delivered')").
        page.wait_for_function("document.querySelector('#history-list').textContent.includes('Delivered')")
        # Execute page.get_by_role('button', name='Offer created').first.click().
        page.get_by_role("button", name="Offer created").first.click()
        # Test invariant: 'Nearest eligible rider' in page.locator('#event-detail').inner_text() must hold or this test fails.
        assert "Nearest eligible rider" in page.locator("#event-detail").inner_text()
        # Execute page.locator('#lab-run').click().
        page.locator("#lab-run").click()
        # Execute page.wait_for_function("document.querySelector('#lab-result').textContent.includes('20 reoffered')").
        page.wait_for_function("document.querySelector('#lab-result').textContent.includes('20 reoffered')")
        # Test invariant: page.locator('#lab-order option').count() == 20 must hold or this test fails.
        assert page.locator("#lab-order option").count() == 20
        # Execute page.locator('#lab-order').select_option(index=1).
        page.locator("#lab-order").select_option(index=1)
        # Test invariant: 'Rider signed off' in page.locator('#lab-detail').inner_text() must hold or this test fails.
        assert "Rider signed off" in page.locator("#lab-detail").inner_text()
        # Iterate over [390, 1280], binding each item to w.
        for w in [390, 1280]:
            # Execute page.set_viewport_size({'width': w, 'height': 850}).
            page.set_viewport_size({"width": w, "height": 850})
            # Test invariant: page.evaluate('document.documentElement.scrollWidth<=innerWidth') must hold or this test fails.
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        # Test invariant: not errors must hold or this test fails.
        assert not errors, errors
        # Report 'PASS Chromium delivery, live support, replay, recovery lab, mobile and desktop widths' to the console.
        print(
            # Supply 'PASS Chromium delivery, live support, replay, recovery lab, mobile and desktop widths' as part of the expression above.
            "PASS Chromium delivery, live support, replay, recovery lab, mobile and desktop widths"
        # Close the multiline expression begun above.
        )
        # Execute browser.close().
        browser.close()
    # Run cleanup even after a failure.
    finally:
        # Execute server.terminate().
        server.terminate()
        # Execute server.wait(timeout=8).
        server.wait(timeout=8)
