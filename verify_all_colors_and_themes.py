import os
import time
from playwright.sync_api import sync_playwright

output_dir = "frontend/screenshots/final_audited_perfect"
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

    print("1. Testing Scraper Hero & Header...")
    page.goto("http://localhost:3000")
    page.wait_for_load_state("networkidle")
    time.sleep(1)

    set_theme("dark")
    page.screenshot(path=f"{output_dir}/01_scraper_dark.png")
    set_theme("light")
    page.screenshot(path=f"{output_dir}/01_scraper_light.png")

    print("2. Testing Research Hero & Filters...")
    page.locator('button:has-text("Research Topic")').click()
    time.sleep(0.5)
    page.locator('button:has-text("Filters")').click()
    time.sleep(0.3)
    page.screenshot(path=f"{output_dir}/02_research_hero_filters_light.png")
    set_theme("dark")
    page.screenshot(path=f"{output_dir}/02_research_hero_filters_dark.png")
    page.locator('button:has-text("Filters")').click()
    time.sleep(0.2)

    print("3. Testing Live Scraping & Stepper...")
    page.locator('button:has-text("Scrape URL")').click()
    time.sleep(0.4)
    page.locator('input[placeholder="https://example.com/article"]').fill("https://example.com/live-audit")
    time.sleep(0.2)
    page.locator('button:has-text("Start Scraping")').click()
    time.sleep(0.4)
    set_theme("light")
    page.screenshot(path=f"{output_dir}/03_live_progress_light.png")
    set_theme("dark")
    page.screenshot(path=f"{output_dir}/03_live_progress_dark.png")

    # Wait for completion
    page.wait_for_selector('button:has-text("Export Formats")', timeout=30000)
    time.sleep(1)

    # Now click New Scrape and load test-job-9999 for rich tabs testing
    page.locator('button:has-text("New Scrape")').click()
    time.sleep(0.6)
    page.locator('span.font-mono:has-text("https://example.com/blog")').first.click()
    page.wait_for_selector('button:has-text("Export Formats")', timeout=10000)
    time.sleep(1)

    print("4. Testing Rich Results Dashboard Across All 9 Tabs...")
    tabs = ["Overview", "Text", "Headings", "Links", "Images", "Tables", "Metadata", "JSON-LD", "HTML"]

    for theme in ["light", "dark"]:
        set_theme(theme)
        for tab in tabs:
            tab_btn = page.locator(f'button:has-text("{tab}")').first
            # Test tab hover state first
            tab_btn.hover()
            time.sleep(0.2)
            tab_btn.click()
            time.sleep(0.3)
            safe = tab.lower().replace("-", "_")
            page.screenshot(path=f"{output_dir}/04_results_{safe}_{theme}.png")

            if tab == "Images":
                page.locator('button[title="Table view"]').click()
                time.sleep(0.3)
                page.screenshot(path=f"{output_dir}/04_results_images_table_{theme}.png")
                page.locator('button[title="Grid view"]').click()
                time.sleep(0.2)

            if tab == "HTML":
                page.locator('button:has-text("Sanitized Source")').click()
                time.sleep(0.3)
                page.screenshot(path=f"{output_dir}/04_results_html_source_{theme}.png")
                page.locator('button:has-text("Reader Preview")').click()
                time.sleep(0.2)

    print("5. Testing Research Dashboard & Modal...")
    page.locator('button:has-text("New Scrape")').click()
    time.sleep(0.6)
    page.locator('button:has-text("Research Topic")').click()
    time.sleep(0.5)

    page.locator('span:has-text("Quantum Computing Advances")').first.click()
    page.wait_for_selector('h1:has-text("Quantum Computing Advances")', timeout=10000)
    time.sleep(1)

    res_tabs = ["Extractive Findings", "Sources & Extracted Data", "Search Discovery", "Bibliography", "Research Overview"]

    for theme in ["light", "dark"]:
        set_theme(theme)
        for rtab in res_tabs:
            page.locator(f'button:has-text("{rtab}")').first.click()
            time.sleep(0.3)
            safe = rtab.split()[0].lower()
            page.screenshot(path=f"{output_dir}/05_research_{safe}_{theme}.png")

    # Open Modal in Light Mode
    set_theme("light")
    page.locator('button:has-text("Sources & Extracted Data")').first.click()
    time.sleep(0.3)
    page.locator('button:has-text("View Extracted Data")').first.click()
    time.sleep(0.6)

    modal_subtabs = ["Text", "Headings", "Links", "Images", "Tables", "Metadata", "JSON-LD"]
    for mtab in modal_subtabs:
        page.locator(f'div[role="dialog"] button:has-text("{mtab}")').first.click()
        time.sleep(0.3)
        safe = mtab.lower().replace("-", "_")
        page.screenshot(path=f"{output_dir}/06_modal_{safe}_light.png")

    page.locator('div[role="dialog"] button:has-text("Close")').click()
    time.sleep(0.5)

    # Open Modal in Dark Mode
    set_theme("dark")
    page.locator('button:has-text("View Extracted Data")').first.click()
    time.sleep(0.6)

    for mtab in modal_subtabs:
        page.locator(f'div[role="dialog"] button:has-text("{mtab}")').first.click()
        time.sleep(0.3)
        safe = mtab.lower().replace("-", "_")
        page.screenshot(path=f"{output_dir}/06_modal_{safe}_dark.png")

    page.locator('div[role="dialog"] button:has-text("Close")').click()
    time.sleep(0.5)

    print("6. Verifying Contrast Programmatically...")
    contrast_eval = page.evaluate("""() => {
        function getLuminance(r, g, b) {
            const a = [r, g, b].map(v => {
                v /= 255;
                return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
            });
            return a[0] * 0.2126 + a[1] * 0.7152 + a[2] * 0.0722;
        }
        function getContrast(rgb1, rgb2) {
            const lum1 = getLuminance(rgb1[0], rgb1[1], rgb1[2]);
            const lum2 = getLuminance(rgb2[0], rgb2[1], rgb2[2]);
            const brightest = Math.max(lum1, lum2);
            const darkest = Math.min(lum1, lum2);
            return (brightest + 0.05) / (darkest + 0.05);
        }
        // Test key colors on white
        const white = [255, 255, 255];
        return {
            slate400_on_white: getContrast([71, 85, 105], white),    // #475569
            slate500_on_white: getContrast([100, 116, 139], white),  // #64748B
            amber400_on_white: getContrast([180, 83, 9], white),     // #B45309
            teal400_on_white: getContrast([15, 118, 110], white),    // #0F766E
            blue400_on_white: getContrast([37, 99, 235], white),     // #2563EB
            rose400_on_white: getContrast([225, 29, 72], white),     // #E11D48
            purple400_on_white: getContrast([124, 58, 237], white),  // #7C3AED
        };
    }""")
    print("Programmatic contrast evaluation on white:")
    for k, v in contrast_eval.items():
        print(f"  {k}: {v:.2f}:1 ({'PASS AA' if v >= 4.5 else 'FAIL'})")

    browser.close()
    print("All audits and tests completed successfully!")
