"""Agent testowy UI PLIKI: prawdziwa mysz (Playwright + Edge).

Uruchamia serwer PLIKI na katalogu testowym, klika, najeżdża, kręci
kółkiem, robi zrzuty i pisze raport JSON. Użycie:
    python tests/agent_ui.py [katalog-testowy]
Wynik: tests/agent-raport.json + tests/agent-zrzuty/*.png
Kod wyjścia 0 = wszystkie sprawdzenia przeszły.
"""
import json
import os
import re
import subprocess
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tests", "agent-zrzuty")
os.makedirs(OUT, exist_ok=True)
checks = []


def check(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})
    print(("OK  " if ok else "FAIL"), name, detail)


def make_fixture(base):
    os.makedirs(os.path.join(base, "folder-a"), exist_ok=True)
    os.makedirs(os.path.join(base, "folder-b"), exist_ok=True)
    for i in range(5):
        with open(os.path.join(base, "folder-a", f"plik-{i}.txt"), "w",
                  encoding="utf-8") as fh:
            fh.write(f"plik {i} w folderze A\n")
    with open(os.path.join(base, "notatka.txt"), "w", encoding="utf-8") as fh:
        fh.write("notatka testowa agenta\n" * 5)
    try:
        from PIL import Image
        Image.new("RGB", (800, 600), (232, 106, 51)).save(
            os.path.join(base, "obraz.png"))
    except Exception:
        pass
    return base


def main():
    from playwright.sync_api import sync_playwright

    fixture = make_fixture(sys.argv[1] if len(sys.argv) > 1
                           else os.path.join(ROOT, "tests", "fixture"))
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "run.py"), "--no-window",
         "--port", "8796", "--path", fixture],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        url = ""
        for _ in range(50):
            line = proc.stdout.readline()
            match = re.search(r"http://127\.0\.0\.1:8796/\?token=\S+", line)
            if match:
                url = match.group(0)
                break
        assert url, "serwer PLIKI nie wystartował"
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(channel="msedge", headless=True)
            except Exception:
                browser = pw.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1600, "height": 1000})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.wait_for_selector(".tile, .node", timeout=15000)
            page.wait_for_timeout(800)
            page.screenshot(path=os.path.join(OUT, "1-start.png"))

            # 1. przełączenie widoku: tarcza znika, nic się nie nakłada
            page.click('[data-view="floating"]')
            page.wait_for_selector("#float-nodes .node", timeout=10000)
            page.wait_for_timeout(500)
            dial_visible = page.is_visible("#dial-view")
            float_visible = page.is_visible("#floating-view")
            check("widok 2 bez nakładania tarczy",
                  float_visible and not dial_visible,
                  f"float={float_visible} dial={dial_visible}")
            page.screenshot(path=os.path.join(OUT, "2-plywajace.png"))

            # 2. hover pokazuje właściwości
            node = page.locator("#float-nodes .node").first
            img_before = node.locator("img").bounding_box()["width"]
            box = node.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2,
                            box["y"] + box["height"] / 2)
            page.wait_for_timeout(700)
            hover_visible = page.is_visible("#hover-card")
            hover_text = page.inner_text("#hover-card") if hover_visible else ""
            check("hover pokazuje właściwości",
                  hover_visible and "Rozmiar" in hover_text,
                  hover_text.replace("\n", " ")[:90])
            page.screenshot(path=os.path.join(OUT, "3-hover.png"))

            # 2b. pliki nie nachodza na siebie
            boxes = page.evaluate("""() => [...document.querySelectorAll(
              '#float-nodes .node')].map(el => { const r =
              el.getBoundingClientRect();
              return [r.left, r.top, r.right, r.bottom]; })""")
            overlap = 0
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    a, b = boxes[i], boxes[j]
                    ox = max(0, min(a[2], b[2]) - max(a[0], b[0]))
                    oy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
                    overlap = max(overlap, ox * oy)
            check("pliki nie nachodzą na siebie", overlap < 400,
                  f"max nakładka {overlap:.0f}px2")

            # 2c. katalog bieżący na środku
            center = page.inner_text(".center-node")
            check("katalog bieżący na środku",
                  "JESTEŚ TU" in center and "fixture" in center,
                  center.replace("\n", " ")[:80])

            # 2d. hover katalogu: krateczki z zawartością + plik rośnie
            page.wait_for_timeout(400)
            squares = page.locator("#hover-card .hprev .sq").count()
            img_after = node.locator("img").bounding_box()["width"]
            check("hover katalogu pokazuje krateczki środka", squares >= 5,
                  f"krateczek: {squares}")
            check("hover powiększa element", img_after > img_before + 10,
                  f"{img_before:.0f}px -> {img_after:.0f}px")
            page.screenshot(path=os.path.join(OUT, "3b-podglad-katalogu.png"))

            # 3. ruch jak w wodzie: transform zmienia się po ruchu myszy
            before = node.evaluate(
                "el => el.style.getPropertyValue('--wx')")
            page.mouse.move(box["x"] - 60, box["y"] - 60, steps=12)
            page.wait_for_timeout(600)
            after = node.evaluate(
                "el => el.style.getPropertyValue('--wx')")
            check("ruch jak w wodzie po ruchu myszy", before != after,
                  f"{before} -> {after}")

            # 4. kółko myszy obraca foldery (pozycje węzłów się zmieniają)
            pos_before = node.bounding_box()
            page.mouse.move(800, 500)
            page.mouse.wheel(0, 600)
            page.wait_for_timeout(600)
            pos_after = page.locator(
                "#float-nodes .node").first.bounding_box()
            moved = abs(pos_before["x"] - pos_after["x"]) + \
                abs(pos_before["y"] - pos_after["y"])
            check("kółko myszy obraca foldery", moved > 15,
                  f"przesunięcie {moved:.0f}px")
            page.screenshot(path=os.path.join(OUT, "4-obrot.png"))

            # 5. klik w folder otwiera folder
            folder = page.locator(
                '#float-nodes .node[data-path$="folder-a"]').first
            folder.click()
            page.wait_for_timeout(900)
            crumbs = page.inner_text("#breadcrumbs")
            check("klik otwiera folder", "folder-a" in crumbs, crumbs)
            page.screenshot(path=os.path.join(OUT, "5-folder.png"))

            # 6. Backspace cofa
            page.keyboard.press("Backspace")
            page.wait_for_timeout(900)
            crumbs = page.inner_text("#breadcrumbs")
            check("Backspace cofa", "folder-a" not in crumbs, crumbs)

            # 7. klik w plik otwiera podgląd 3/4 ekranu
            page.locator(
                '#float-nodes .node[data-path$="notatka.txt"]').first.click()
            page.wait_for_timeout(900)
            viewer = page.is_visible("#viewer")
            vbox = page.locator(".viewer-box").bounding_box() if viewer else {}
            check("klik w plik otwiera podgląd 3/4",
                  viewer and vbox.get("width", 0) > 1000,
                  f"szerokość {vbox.get('width', 0):.0f}px")
            page.screenshot(path=os.path.join(OUT, "6-podglad.png"))
            page.keyboard.press("Escape")

            check("brak błędów JS", not errors, "; ".join(errors)[:200])
            browser.close()
    finally:
        proc.terminate()
    report = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": checks,
              "passed": sum(c["ok"] for c in checks), "total": len(checks)}
    with open(os.path.join(ROOT, "tests", "agent-raport.json"), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"AGENT: {report['passed']}/{report['total']}")
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
