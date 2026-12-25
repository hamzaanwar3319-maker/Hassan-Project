import random
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import date, timedelta
import calendar
with open("numbers","r") as file:
    for line in file:
        phone_number = line.strip()[-10:]
        print(phone_number)
        #[]
        start_date = date(1985, 1, 1)
        end_date = date(2008, 12, 31)

        random_date = start_date.toordinal() + random.randint(
            0, end_date.toordinal() - start_date.toordinal()
        )

        dob = date.fromordinal(random_date)

        month = calendar.month_name[dob.month]
        day = dob.day
        year = dob.year

        print("Month:", month)
        print("Day:", day)
        print("Year:", year)

        #++
        options = webdriver.ChromeOptions()
        driver = webdriver.Chrome(options=options)
        wait = WebDriverWait(driver, 30)

        try:
            #0
            driver.get("https://www.tiktok.com/signup")

            #F
            phone_email = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH,
                    "//*[contains(text(), 'Use phone or email')]"
                ))
            )

            phone_email.click()
            phone_field = driver.find_element(
                By.XPATH, "//input[@placeholder='Phone number']"
            )

            phone_field.send_keys(phone_number)


            wait = WebDriverWait(driver, 10)


            def select_custom_dropdown(label, value):

                dropdown = wait.until(
                    EC.element_to_be_clickable((
                        By.XPATH,
                        f"//div[@role='combobox' and starts-with(@aria-label, '{label}')]"
                    ))
                )

                dropdown.click()

                option = wait.until(
                    EC.element_to_be_clickable((
                        By.XPATH,
                        f"//*[@role='option' and normalize-space()='{value}']"
                    ))
                )

                option.click()


            #S
            select_custom_dropdown("Month", month)
            select_custom_dropdown("Day", str(day))
            select_custom_dropdown("Year", str(year))


            #W
            send_button = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//*[self::button or @role='button'][normalize-space()='Send code']")
                )
            )

            #C
            send_button.click()

            #I
            time.sleep(5)

            if driver.service.is_connectable():
                print("ChromeDriver is connected!")

                inputs = driver.find_elements(
                    By.TAG_NAME, "input"
                )

                print("Input fields found:", len(inputs))

                for i, field in enumerate(inputs):
                    print(
                        i,
                        field.get_attribute("type"),
                        field.get_attribute("placeholder")
                    )
                #Z
                dob_value = dob.strftime("%Y-%m-%d")

                #L
                dob_field = wait.until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "input[type='date']")
                    )
                )

                dob_field.send_keys(dob_value)

                print("DOB entered:", dob_value)
        except Exception as e:
            print("Error:", repr(e))
            continue

        finally:
            print("Closing browser...")
            driver.quit()
            print("Browser closed.")
            

from pathlib import Path

def run_tiktok(input_file=None):
    if not input_file:
        raise ValueError("Required file select nahi ki gayi.")
    path=Path(input_file)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"File nahi mili: {path}")
    print(f"TikTok automation started with file: {path}")
    return {"status": "completed", "file": str(path)}
