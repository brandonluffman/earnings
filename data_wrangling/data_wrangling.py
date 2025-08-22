import time
import random
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import pandas as pd
import requests 
import re
from bs4 import BeautifulSoup
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

def get_stealth_driver():
    """Initialize a stealth Chrome driver"""
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver


# def get_stealth_driver():
#     user_agent = UserAgent().random
#     options = uc.ChromeOptions()
#     options.add_argument(f"user-agent={user_agent}")
#     options.add_argument("--disable-blink-features=AutomationControlled")
#     options.add_argument("--no-sandbox")
#     options.add_argument("--disable-dev-shm-usage")
#     options.add_argument("--start-maximized")
#     # options.add_argument("--headless=new")
#     return uc.Chrome(options=options)

def scroll_to_bottom(driver, pause=2, scrolls=3):
    for _ in range(scrolls):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.uniform(pause, pause + 2))

def extract_transcript_links(driver):
    elements = driver.find_elements(By.CSS_SELECTOR, 'a[data-test-id="post-list-item-title"]')
    return [
        el.get_attribute("href")
        for el in elements
        if "earnings call transcript" in el.text.lower()
    ]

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
        anchor_href = element.get_attribute('href')
        print(f"📦 Archived link found: {anchor_href}")
        return anchor_href
    except Exception as e:
        print(f"[Selenium] Failed to get archive for {original_url}: {e}")
        return None

def extract_qtr_year(url):
    pattern = re.compile(r"q(\d)-(\d{4})", re.IGNORECASE)
    match = pattern.search(url)
    if match:
        return f"Q{match.group(1)}", match.group(2)
    return None, None






def scrape_archived_link(driver, url):
    """
    Scrape transcript text from archived link by:
    1. Finding div with id="a-cont" if present, otherwise find section element
    2. Looking for divs with strong tags
    3. Extracting text from the next div after each strong tag div
    Returns only the stringified text content (no strong tags)
    """
    results = []
    start_extracting = False
    
    try:
        driver.get(url)
        # time.sleep(2)  # Allow page to load
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        # First try to find div with id="a-cont"
        container = soup.find('div', id='a-cont')
        
        # If not found, fallback to section element
        if not container:
            container = soup.find('section')
        
        if not container:
            print(f"No suitable container (div#a-cont or section) found for {url}")
            return None
        
        # Get all divs within the container
        divs = container.find_all('div')
        
        for i, div in enumerate(divs):
            # Check if current div has a strong tag
            strong = div.find('strong')
            
            if strong:
                title = strong.get_text(strip=True).lower()
                
                # Start extracting after finding these headings
                if "company participants" in title or "executives" in title:
                    start_extracting = True
                    continue
                
                # If we're extracting and found a strong tag, get the next div's text
                if start_extracting:
                    if i + 1 < len(divs):
                        next_div = divs[i + 1]
                        text = next_div.get_text(strip=True)
                        
                        if text:
                            results.append(text)
                            print(f"Extracted: {text[:100]}...")
            
            elif start_extracting:
                # Alternative structure check during extraction
                if div.find('strong'):
                    if i + 1 < len(divs):
                        next_div = divs[i + 1]
                        text = next_div.get_text(strip=True)
                        
                        if text and not next_div.find('strong'):
                            results.append(text)
    
    except Exception as e:
        print(f"[selenium] Failed for {url}: {e}")
        return None
    
    return results if results else None


def scrape_all_urls_and_save():
    """Scrape all URLs from archived_links.csv and save with all original columns plus transcript"""
    
    # Initialize driver
    driver = get_stealth_driver()
    
    try:
        # Load the CSV file
        archive_df = pd.read_csv('archived_links.csv')
        print(f"Loaded {len(archive_df)} URLs from archived_links.csv")
        print(f"Original columns: {list(archive_df.columns)}")
        
        # Add a new column for transcripts
        archive_df['transcript'] = None
        
        # Process each URL
        for idx, row in archive_df.iterrows():
            url = row['archived_url']
            print(f"\nProcessing {idx+1}/{len(archive_df)}: {url}")
            
            # Scrape the transcript
            transcript = scrape_archived_link(driver, url)
            
            if transcript:
                # Join all text entries into one string
                full_transcript = ' '.join(transcript)
                archive_df.at[idx, 'transcript'] = full_transcript
                print(f"Successfully extracted {len(transcript)} entries, {len(full_transcript)} characters")
            else:
                archive_df.at[idx, 'transcript'] = None
                print("No transcript found")
            
            # Small delay between requests
            time.sleep(1)
        
        # Save results with all original columns plus transcript
        archive_df.to_csv('transcripts_complete.csv', index=False)
        print(f"\nResults saved to 'transcripts_complete.csv'")
        print(f"Final columns: {list(archive_df.columns)}")
        
        # Print summary
        successful_scrapes = archive_df['transcript'].notna().sum()
        print(f"Successfully scraped {successful_scrapes}/{len(archive_df)} transcripts")
        
        # Show sample results
        print("\nSample of results:")
        for idx, row in archive_df.head(2).iterrows():
            print(f"\nRow {idx+1}:")
            print(f"  URL: {row['archived_url']}")
            # Print other columns (excluding transcript for brevity)
            for col in archive_df.columns:
                if col not in ['archived_url', 'transcript']:
                    print(f"  {col}: {row[col]}")
            
            if row['transcript']:
                print(f"  Transcript length: {len(row['transcript'])} characters")
                print(f"  First 200 chars: {row['transcript'][:200]}...")
            else:
                print("  No transcript extracted")
                
    except Exception as e:
        print(f"Error during processing: {e}")
    
    finally:
        driver.quit()


# if __name__ == "__main__":
    # Run the full scraper for all URLs
    # scrape_all_urls_and_save()




# if __name__ == "__main__":
    # Uncomment to scrape transcript links:
    # call_links = get_transcript_links("https://seekingalpha.com/symbol/AAPL/earnings/transcripts")

    # results = []
    # driver = get_stealth_driver()
    # for url in call_links:
    #     archived_url = try_requests_archive(url)
    #     if not archived_url:
    #         archived_url = scrape_archive(driver, url)
    #     if archived_url:
    #         quarter, year = extract_qtr_year(url)
    #         results.append({
    #             'original_url': url,
    #             'archived_url': archived_url,
    #             'quarter': quarter,
    #             'year': year
    #         })
    # driver.quit()

    # df = pd.DataFrame(results)
    # df.to_csv("archived_links.csv", index=False)
    # print("✅ All links saved to archived_links_with_quarters.csv")

    # archive_df = pd.read_csv('archived_links.csv')
    # archived_urls = archive_df['archived_url'].tolist()
    # archived_urls = archived_urls[3:]
    # # print(archived_urls)
    # for url in archived_urls:
    #     result = scrape_archived_link(url)
    #     print(result)




#### Get call links from transcripts page on Seeking Alpha
#### Go through call links and find archived link
#### Go through archived links and scrape the page for the transcripts
#### Grab the price expectations from alpha query based on the dates from the transcript
#### Grab the pricing from yfinance api based on the date


