import time
import random
import pandas as pd
import requests 
import re
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import undetected_chromedriver as uc
from fake_useragent import UserAgent
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# def get_stealth_driver():
#     """Initialize a stealth Chrome driver"""
#     chrome_options = Options()
#     chrome_options.add_argument('--headless')
#     chrome_options.add_argument('--no-sandbox')
#     chrome_options.add_argument('--disable-dev-shm-usage')
#     chrome_options.add_argument('--disable-gpu')
#     chrome_options.add_argument('--window-size=1920,1080')
#     chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
#     driver = webdriver.Chrome(options=chrome_options)
#     return driver


def get_stealth_driver():
    user_agent = UserAgent().random
    options = uc.ChromeOptions()
    options.add_argument(f"user-agent={user_agent}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    # options.add_argument("--headless=new")
    return uc.Chrome(options=options)

def scroll_to_bottom(driver, pause=2, scrolls=3):
    for _ in range(scrolls):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.uniform(pause, pause + 2))


def extract_transcript_links(driver):
    elements = driver.find_elements(By.CSS_SELECTOR, 'a[data-test-id="post-list-item-title"]')
    return [el.get_attribute("href") for el in elements if "earnings call transcript" in el.text.lower()]


def get_transcript_links(ticker_url):
    driver = get_stealth_driver()
    hrefs = []
    try:
        driver.get(ticker_url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[data-test-id="card-container-transcripts"]'))
        )
        time.sleep(random.uniform(2, 4))
        scroll_to_bottom(driver, pause=2, scrolls=5)
        hrefs = extract_transcript_links(driver)
    except (TimeoutException, WebDriverException) as e:
        print(f"[ERROR] Failed to load: {e}")
    finally:
        driver.quit()
    return hrefs


def try_requests_archive(original_url):
    try:
        archive_url = f"https://archive.is/{original_url}"
        resp = requests.get(archive_url, timeout=10)
        if resp.status_code == 200 and 'TEXT-BLOCK' in resp.text:
            soup = BeautifulSoup(resp.text, 'html.parser')
            anchor = soup.select_one('div.TEXT-BLOCK a')
            if anchor and anchor.get('href'):
                return anchor['href']
    except Exception as e:
        print(f"[requests] Failed for {original_url}: {e}")
    return None


def scrape_archive(driver, original_url):
    archived_url = f'https://archive.is/{original_url}'
    try:
        driver.get(archived_url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'div.TEXT-BLOCK a'))
        )
        element = driver.find_element(By.CSS_SELECTOR, 'div.TEXT-BLOCK a')
        return element.get_attribute('href')
    except Exception as e:
        print(f"[Selenium] Failed to get archive for {original_url}: {e}")
        return None


def extract_qtr_year(url):
    match = re.search(r"q(\d)-(\d{4})", url, re.IGNORECASE)
    if match:
        return f"Q{match.group(1)}", match.group(2)
    return None, None


def scrape_archived_link(driver, url):
    results = []
    start_extracting = False
    try:
        driver.get(url)
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        container = soup.find('div', id='a-cont') or soup.find('section')
        if not container:
            print(f"No suitable container for {url}")
            return None

        divs = container.find_all('div')
        seen_texts = set()  # Add this before the loop

        for i, div in enumerate(divs):
            strong = div.find('strong')
            if strong:
                title = strong.get_text(strip=True).lower()
                if "company participants" in title or "executives" in title:
                    start_extracting = True
                    continue
                if start_extracting and i + 1 < len(divs):
                    next_div = divs[i + 1]
                    text = next_div.get_text(strip=True)
                    if text and text not in seen_texts:
                        results.append(text)
                        seen_texts.add(text)
            elif start_extracting:
                text = div.get_text(strip=True)
                if text and text not in seen_texts:
                    results.append(text)
                    seen_texts.add(text)
    except Exception as e:
        print(f"[Scraping failed] {url}: {e}")
        return None
    return results if results else None


def run_full_pipeline(ticker_url):
    # === STEP 1: Extract original transcript URLs ===
    print(f"🔍 Getting transcript links from {ticker_url}")
    call_links = get_transcript_links(ticker_url)
    print(f"✅ Found {len(call_links)} transcript links")

    # === STEP 2: Archive them ===
    driver = get_stealth_driver()
    results = []
    for url in call_links:
        archived_url = try_requests_archive(url)
        if not archived_url:
            archived_url = scrape_archive(driver, url)
        if archived_url:
            quarter, year = extract_qtr_year(url)
            results.append({
                'original_url': url,
                'archived_url': archived_url,
                'quarter': quarter,
                'year': year
            })
    driver.quit()

    df = pd.DataFrame(results)
    df.to_csv("archived_links.csv", index=False)
    print("💾 Archived links saved to 'archived_links.csv'")

    # === STEP 3: Scrape transcripts from archive ===
    driver = get_stealth_driver()
    archive_df = pd.read_csv('archived_links.csv')
    archive_df['transcript'] = None

    for idx, row in archive_df.iterrows():
        print(f"\n📄 Scraping transcript {idx+1}/{len(archive_df)}")
        transcript = scrape_archived_link(driver, row['archived_url'])
        if transcript:
            archive_df.at[idx, 'transcript'] = ' '.join(transcript)
        else:
            print("❌ No transcript found.")

        time.sleep(1)

    driver.quit()

    archive_df.to_csv('transcripts_complete.csv', index=False)
    print("\n✅ Final transcripts saved to 'transcripts_complete.csv'")
    print(f"Extracted {archive_df['transcript'].notna().sum()} transcripts out of {len(archive_df)}")


# === RUN ===
if __name__ == "__main__":
    run_full_pipeline("https://seekingalpha.com/symbol/AAPL/earnings/transcripts")