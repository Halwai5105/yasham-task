from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import time
import csv

# Setup headless Chrome
options = Options()
options.add_argument("--headless")
options.add_argument("--disable-gpu")
options.add_argument("--log-level=3")
options.add_experimental_option('excludeSwitches', ['enable-logging'])

driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)

# Base URL
base_url = "https://search.earth911.com/?what=Electronics&where=10001&max_distance=100&country=US&province=NY&city=New+York&region=New+York&postal_code=10001&latitude=40.74807084035&longitude=-73.99234262099&sponsor=&list_filter=all&page={}"

page = 1
total_entries = 0
all_data = []
unique_entries = set()  # To track duplicates

while True:
    driver.get(base_url.format(page))
    time.sleep(3)

    try:
        result_links = driver.find_elements(By.CSS_SELECTOR, "ul.result-list li a[href]")
        links = [r.get_attribute("href") for r in result_links]
    except:
        links = []

    page_entries = []

    for href in links:
        try:
            driver.execute_script("window.open(arguments[0]);", href)
            driver.switch_to.window(driver.window_handles[-1])
            time.sleep(2)

            try:
                h1_text = driver.find_element(By.CLASS_NAME, "back-to.noprint").text.strip()
                if " - " in h1_text:
                    business_title, updated_date = map(str.strip, h1_text.split(" - ", 1))
                else:
                    business_title, updated_date = h1_text, ""
            except:
                business_title, updated_date = "", ""

            try:
                addr_tags = driver.find_elements(By.CLASS_NAME, "addr")
                address_list = [a.text.strip() for a in addr_tags if a.text.strip()]
                street_address = " | ".join(address_list)
            except:
                street_address = ""

            try:
                material_tags = driver.find_elements(By.CSS_SELECTOR, ".materials-accepted .material.no-link")
                materials = ", ".join([m.text.strip() for m in material_tags if m.text.strip()])
            except:
                materials = ""

            # Generate a unique key to avoid duplicates
            entry_key = f"{business_title}|{updated_date}|{street_address}"

            if entry_key not in unique_entries:
                entry = {
                    "business_name": business_title,
                    "updated_date": updated_date,
                    "street_address": street_address,
                    "materials_accepted": materials
                }
                page_entries.append(entry)
                unique_entries.add(entry_key)

            driver.close()
            driver.switch_to.window(driver.window_handles[0])

        except WebDriverException:
            if len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
            continue

    print(f"Found {len(page_entries)} from page {page}")
    total_entries += len(page_entries)
    all_data.extend(page_entries)

    # Check if last page
    try:
        driver.find_element(By.CSS_SELECTOR, "span.no-next")
        break
    except NoSuchElementException:
        page += 1
        continue

driver.quit()
print(f"\nTotal {total_entries} from {page} pages")

# Write to CSV with utf-8-sig to prevent BOM issues
with open("earth911_results.csv", "w", newline="", encoding="utf-8-sig") as csvfile:
    fieldnames = ["business_name", "updated_date", "street_address", "materials_accepted"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

    writer.writeheader()
    writer.writerows(all_data)

print("✅ Clean, duplicate-free data saved to 'earth911_results.csv'")
