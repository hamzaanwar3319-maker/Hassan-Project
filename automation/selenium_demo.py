"""Safe Selenium smoke test for HAS.

Opens the public example.com demo page, reads its title, and closes the browser.
Uploaded text is treated only as data and is never executed.
"""

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait


def selenium_demo(content: str) -> dict:
    if not isinstance(content, str):
        raise ValueError("Task input must be text.")

    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(options=options)

    try:
        driver.get("https://example.com")
        WebDriverWait(driver, 20).until(lambda browser: bool(browser.title))

        return {
            "task": "selenium_demo",
            "page_title": driver.title,
            "page_url": driver.current_url,
            "uploaded_characters": len(content),
            "status": "success",
        }
    finally:
        driver.quit()
