from playwright.sync_api import sync_playwright
import sys, json
from pathlib import Path

Path(".run").mkdir(exist_ok=True)
p = sync_playwright().start()
b = p.chromium.launch(
    executable_path=__import__("shutil").which("chromium") or __import__("os").getenv("CHROME_PATH"), headless=True
)
q = b.new_page(viewport={"width": 1430, "height": 980})
q.set_default_timeout(13000)
url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8790/"
errors = []
q.on("pageerror", lambda e: errors.append(str(e)))
q.on(
    "request",
    lambda r: (
        errors.append("remote " + r.url)
        if r.url.startswith("http") and not r.url.startswith(url)
        else None
    ),
)


def click(name):
    q.get_by_role("button", name=name, exact=True).click()


def shot(name):
    q.evaluate("document.fonts.ready")
    q.screenshot(path=".run/" + name + ".png", full_page=True)


def sizes():
    for w in (360, 390, 768, 970, 1175, 1430):
        q.set_viewport_size({"width": w, "height": 980})
        delta = q.evaluate("document.documentElement.scrollWidth-innerWidth")
        if delta > 1:
            errors.append("overflow " + str(w) + " " + str(delta))


q.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
q.goto(url)
click("Explore the simulator")
q.locator(".timeline").wait_for()
q.locator(".timeline button").nth(3).click()
q.wait_for_timeout(850)
shot("running")
sizes()
print("Intro and timeline ready", flush=True)
q.locator(".config summary").click()
q.locator('input[maxlength="240"]').first.fill("Controlled classroom note")
q.locator('input[maxlength="240"]').last.fill("Revised classroom note")
q.locator(".config summary").click()
click("Run simulation")
click("Pause")
click("Next step")
click("Previous step")
click("Faster")
click("Slower")
q.locator("h1").click()
q.keyboard.press("ArrowRight")
assert "02" in q.locator(".player strong").inner_text()
q.keyboard.press("ArrowLeft")
q.keyboard.press("+")
assert "1.25" in q.locator(".speed b").inner_text()
q.keyboard.press("Space")
q.get_by_role("button", name="Pause").wait_for()
q.keyboard.press("Space")
click("Restart")
click("Jump to result →")
assert "Revised classroom note" in q.locator(".messages").inner_text()
print("Playback, timing, keyboard and two-link delivery passed")
shot("relay")
with q.expect_download() as download:
    q.locator(".heading a").click()
d = json.loads(download.value.path().read_text())
assert "classroom note" not in str(d) and d["status"] == "compromised"
q.locator(".config summary").click()
q.locator('input[maxlength="16"]').first.fill("Sara")
q.locator('input[maxlength="16"]').last.fill("Ali")
message = "Controlled classroom note <img src=x> & hello"
q.locator('input[maxlength="240"]').first.fill(message)
q.locator(".config summary").click()
for scenario, outcome in [("S1", "secure"), ("S3", "compromised"), ("S5", "blocked")]:
    q.locator(".config select").select_option(scenario)
    with q.expect_response(lambda r: r.url.endswith("/api/simulations") and r.request.method == "POST") as pending:
        click("Run simulation")
    run = pending.value.json()
    click("Pause")
    assert run["status"] == outcome
    retained = []
    for i, step in enumerate(run["steps"]):
        if i:
            click("Next step")
        current = q.locator(".event.current")
        assert current.count() and all(t == f"Step {i+1}" for t in current.locator("small").all_inner_texts())
        assert sorted(current.locator("code").all_text_contents()) == sorted(q.locator(".explainer code").all_text_contents())
        assert q.locator(".explainer h2").inner_text() == q.locator(".timeline [aria-current]").get_attribute("title")
        text = q.locator(".stage").inner_text()
        assert "Alice" not in text and "Bob" not in text
        if step["action"] in ("encrypt", "relay"):
            retained.extend([step["data"]["Ciphertext"], message if step["action"]=="encrypt" else "Revised classroom note"])
        assert all(v in q.locator(".keyarea").text_content() for v in retained)
        if step["action"] == "read":
            assert message in current.last.text_content()
        if step["action"] == "verify":
            assert "FAKE" in q.locator(".explainer").inner_text()
        if step["action"] == "receive":
            assert current.last.locator("code").inner_text() == run["delivery"]["received"]
    assert q.locator(".result."+outcome).count()
    assert not q.locator(".stage img").count()
    assert bool(retained) == (scenario != "S5")
    sizes()
    print(scenario, len(run["steps"]), outcome, flush=True)
shot("reject")
q.set_viewport_size({"width": 390, "height": 844})
shot("small")
sizes()
click("Compare")
q.locator(".two").wait_for()
shot("compare")
sizes()
click("Tests")
click("Run checks")
q.locator(".guide .result").nth(2).wait_for()
shot("checks")
sizes()
q.locator(".guide .link").last.click()
q.locator(".timeline").wait_for()
click("Guide")
q.locator(".flow").first.wait_for()
shot("guide")
sizes()
click("History")
q.locator(".items button").first.wait_for()
sizes()
q.locator(".items button").first.click()
q.locator(".timeline").wait_for()
q.get_by_label("Change theme").click()
assert not q.locator("html.light").count()
shot("light")
print(
    "Report privacy, signatures, comparisons, 3 scenarios, guide, history and light theme passed"
)
q.goto(url + "docs")
q.locator(".opblock").first.wait_for()
print("Local Swagger operations", q.locator(".opblock").count())
print(errors)
assert not errors
b.close()
