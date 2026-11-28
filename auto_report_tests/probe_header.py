from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    p = b.new_page()
    p.goto("http://localhost:5000")
    p.wait_for_selector("#hdrAuthBtn")
    p.click("#hdrAuthBtn")
    p.wait_for_selector("#authModal.show")
    p.fill("#loginUsername", "khach1")
    p.fill("#loginPass", "123456")
    p.click("#formLogin button[type=submit]")
    p.wait_for_timeout(2500)
    print("URL", p.url)
    print("AUTHBTN", p.eval_on_selector("#hdrAuthBtn", "e=>e.outerHTML")[:500])
    print("BADGE", p.text_content("#cartBadge"))
    print("TOAST", repr(p.text_content("#toast")))
    print("has logout:", p.locator("text=Đăng xuất").count())
    b.close()
