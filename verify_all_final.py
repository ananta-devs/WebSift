import os
import time
from playwright.sync_api import sync_playwright

output_dir = "frontend/screenshots/final_verified"
os.makedirs(output_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="C:/Program Files/Google/Chrome/Application/chrome.exe",
        headless=True
    )
    context = browser.new_context(viewport={"width": 1440, "height": 960})
    page = context.new_page()

    def set_theme(target_theme):
        is_light = page.evaluate("() => document.documentElement.classList.contains('light')")
        if (target_theme == "light" and not is_light) or (target_theme == "dark" and is_light):
            page.locator('button[aria-label="Toggle Theme"]').click()
            time.sleep(0.4)

    print("1. Testing Scraper Hero & Recent Jobs...")
    page.goto("http://localhost:3000")
    page.wait_for_load_state("networkidle")
    time.sleep(1)

    set_theme("dark")
    page.screenshot(path=f"{output_dir}/01_scraper_hero_dark.png")
    set_theme("light")
    page.screenshot(path=f"{output_dir}/01_scraper_hero_light.png")

    print("2. Testing Research Hero & Filters...")
    page.locator('button:has-text("Research Topic")').click()
    time.sleep(0.5)
    page.screenshot(path=f"{output_dir}/02_research_hero_light.png")
    # Open filters
    page.locator('button:has-text("Filters")').click()
    time.sleep(0.3)
    page.screenshot(path=f"{output_dir}/02_research_hero_filters_light.png")
    set_theme("dark")
    page.screenshot(path=f"{output_dir}/02_research_hero_filters_dark.png")
    page.locator('button:has-text("Filters")').click() # close

    print("3. Testing Live Scraping & Results Dashboard (All 9 Tabs)...")
    page.locator('button:has-text("Scrape URL")').click()
    time.sleep(0.5)
    page.locator('input[type="text"]').fill("https://example.com")
    time.sleep(0.3)
    page.locator('button:has-text("Start Scraping")').click()
    time.sleep(0.4)

    # Capture live progress stepper
    page.screenshot(path=f"{output_dir}/03_live_progress_dark.png")
    set_theme("light")
    page.screenshot(path=f"{output_dir}/03_live_progress_light.png")

    # Wait for results dashboard
    page.wait_for_selector('button:has-text("Export Formats")', timeout=30000)
    time.sleep(1)

    tabs = ["Overview", "Text", "Headings", "Links", "Images", "Tables", "Metadata", "JSON-LD", "HTML"]

    # Verify tabs in Light Mode
    set_theme("light")
    for tab in tabs:
        page.locator(f'button:has-text("{tab}")').first.click()
        time.sleep(0.3)
        safe = tab.lower().replace("-", "_")
        page.screenshot(path=f"{output_dir}/04_results_light_{safe}.png")

    # Verify tabs in Dark Mode
    set_theme("dark")
    for tab in tabs:
        page.locator(f'button:has-text("{tab}")').first.click()
        time.sleep(0.3)
        safe = tab.lower().replace("-", "_")
        page.screenshot(path=f"{output_dir}/04_results_dark_{safe}.png")

    # Click New Scrape
    page.locator('button:has-text("New Scrape")').click()
    time.sleep(0.8)

    print("4. Testing Research Dashboard (All 5 Tabs) & Modal (All 7 Sub-tabs)...")
    page.locator('button:has-text("Research Topic")').click()
    time.sleep(0.5)

    # Click the research job row
    page.locator('span:has-text("Quantum Computing Advances")').first.click()
    time.sleep(1.5)
    page.wait_for_selector('h1:has-text("Quantum Computing Advances")', timeout=10000)

    res_tabs = ["Extractive Findings", "Sources & Extracted Data", "Search Discovery", "Bibliography", "Research Overview"]

    # In Dark Mode
    set_theme("dark")
    for rtab in res_tabs:
        page.locator(f'button:has-text("{rtab}")').first.click()
        time.sleep(0.3)
        safe = rtab.split()[0].lower()
        page.screenshot(path=f"{output_dir}/05_research_dark_{safe}.png")

    # In Light Mode
    set_theme("light")
    for rtab in res_tabs:
        page.locator(f'button:has-text("{rtab}")').first.click()
        time.sleep(0.3)
        safe = rtab.split()[0].lower()
        page.screenshot(path=f"{output_dir}/05_research_light_{safe}.png")

    # Open Modal in Light Mode
    page.locator('button:has-text("Sources & Extracted Data")').first.click()
    time.sleep(0.3)
    page.locator('button:has-text("View Extracted Data")').first.click()
    time.sleep(0.8)

    modal_subtabs = ["Text", "Headings", "Links", "Images", "Tables", "Metadata", "JSON-LD"]
    for mtab in modal_subtabs:
        page.locator(f'div[role="dialog"] button:has-text("{mtab}")').first.click()
        time.sleep(0.3)
        safe = mtab.lower().replace("-", "_")
        page.screenshot(path=f"{output_dir}/06_modal_light_{safe}.png")

    # Close modal
    page.locator('div[role="dialog"] button:has-text("Close")').click()
    time.sleep(0.5)

    # Toggle to Dark Mode and open modal in Dark Mode
    set_theme("dark")
    page.locator('button:has-text("View Extracted Data")').first.click()
    time.sleep(0.8)

    for mtab in modal_subtabs:
        page.locator(f'div[role="dialog"] button:has-text("{mtab}")').first.click()
        time.sleep(0.3)
        safe = mtab.lower().replace("-", "_")
        page.screenshot(path=f"{output_dir}/06_modal_dark_{safe}.png")

    page.locator('div[role="dialog"] button:has-text("Close")').click()
    time.sleep(0.5)

    # Return to home and verify Recent Jobs click row selection
    page.locator('button:has-text("New Research")').click()
    time.sleep(0.8)
    page.locator('button:has-text("Scrape URL")').click()
    time.sleep(0.5)

    # Test clicking row of the new scrape
    print("5. Testing RecentJobs row clickability...")
    page.locator('span.font-mono:has-text("https://example.com")').first.click()
    time.sleep(1.5)
    page.wait_for_selector('button:has-text("Export Formats")', timeout=10000)
    print("Successfully opened job result via row click!")

    browser.close()
    print("ALL MANUAL AND AUTOMATED CHROME TESTS COMPLETED SUCCESSFULLY!")
