"""Kiem tra nhanh luong UI se dua vao Selenium IDE (khong ghi ket qua bao cao)."""
from playwright.sync_api import sync_playwright

BASE = "http://localhost:5000"

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(BASE)
    page.wait_for_selector("#hdrAuthBtn", state="visible", timeout=15000)
    page.click("#hdrAuthBtn")
    page.wait_for_selector("#authModal.show", timeout=10000)
    page.fill("#loginUsername", "khach1")
    page.fill("#loginPass", "123456")
    page.click("#formLogin button[type='submit']")
    page.wait_for_selector(".add-cart-btn", state="visible", timeout=15000)
    page.wait_for_timeout(1500)
    before = page.text_content("#cartBadge").strip()
    first = page.locator(".add-cart-btn").first
    print("before badge:", before, "| button text:", first.inner_text().strip())
    first.click()
    page.wait_for_timeout(2000)
    after = page.text_content("#cartBadge").strip()
    toast = page.text_content("#toast").strip()
    print("after badge:", after)
    print("toast:", toast)
    page.click("text=Giỏ hàng")
    page.wait_for_timeout(800)
    print("cart overlay shown:", page.locator("#cartOverlay.show").count())
    print("cart items:", page.locator("#cartItemsList").inner_text()[:300].replace("\n", " | "))
    browser.close()
