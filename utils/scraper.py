import time
import re
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
from urllib.parse import urljoin, urlparse

def is_valid_email(email):
    invalid_patterns = ["sentry.io", "wixpress.com", "@4x.png", "no-reply"]
    return all(p not in email.lower() for p in invalid_patterns) and not re.match(r".*@.*\.(png|jpg|jpeg|svg|gif)$", email)

def clean_phone_number(phone):
    phone = re.sub(r"[^\d+]", "", phone)
    if len(phone) >= 10 and phone.startswith(('+91', '6', '7', '8', '9')):
        return phone
    return None

def extract_email_phone(website_url):
    headers = {"User-Agent": "Mozilla/5.0"}

    def fetch_page(url):
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                return res.text
        except Exception as e:
            print(f"[ERROR] Failed to fetch {url}: {e}")
        return ""

    def parse_contacts(html):
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(" ", strip=True)

        mailtos = [a.get("href") for a in soup.find_all("a", href=True) if a["href"].startswith("mailto:")]
        mailtos = [href.replace("mailto:", "").strip() for href in mailtos]

        emails_regex = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
        emails = list(set(mailtos + emails_regex))
        phones = re.findall(r"(\+91[\s\-]?[6-9]\d{9}|[6-9]\d{9})", text)

        valid_emails = [e for e in emails if is_valid_email(e)]
        valid_phones = [clean_phone_number(p) for p in phones if clean_phone_number(p)]

        return valid_emails, valid_phones

    parsed_url = urlparse(website_url)
    if any(social in parsed_url.netloc for social in ["instagram", "facebook", "linkedin"]):
        return "", ""

    emails, phones = [], []
    html = fetch_page(website_url)
    if html:
        emails, phones = parse_contacts(html)

    if not emails or not phones:
        for path in ["/contact", "/about", "/contact-us", "/about-us"]:
            html = fetch_page(urljoin(website_url, path))
            e, p = parse_contacts(html)
            emails = emails or e
            phones = phones or p
            if emails or phones:
                break

    return ", ".join(emails[:2]), ", ".join(phones[:2])

def scrape_google_maps(industry, location, limit):
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--log-level=3")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)
    search_url = f"https://www.google.com/maps/search/{industry}+in+{location}"
    driver.get(search_url)
    time.sleep(5)

    results = []
    cards = driver.find_elements(By.CSS_SELECTOR, 'div.Nv2PK')[:limit]

    for i, card in enumerate(cards):
        try:
            driver.execute_script("arguments[0].scrollIntoView();", card)
            card.click()
            time.sleep(3)

            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'h1.DUwDvf')))
            name = driver.find_element(By.CSS_SELECTOR, 'h1.DUwDvf').text.strip()

            try:
                phone = driver.find_element(By.XPATH, "//span[contains(@aria-label, 'Phone')]").text.strip()
            except:
                phone = ""

            try:
                website_element = driver.find_element(By.XPATH, "//a[contains(@aria-label, 'Website')]")
                website = website_element.get_attribute("href")
            except:
                website = ""

            email, site_phone = "", ""
            if website:
                email, site_phone = extract_email_phone(website)
                if not phone and site_phone:
                    phone = site_phone

            results.append({
                "Company Name": name,
                "Website": website,
                "Phone": phone,
                "Email": email
            })
            print(f"[{i+1}] {name} | {phone} | {email} | {website}")

        except Exception as e:
            print(f"[{i}] Error: {e}")
            continue

    driver.quit()
    return results
