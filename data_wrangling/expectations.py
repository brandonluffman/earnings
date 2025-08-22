import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time
import csv


def get_stealth_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-blink-features=AutomationControlled")
    driver = webdriver.Chrome(options=options)
    return driver

def scrape_expectations(target_dates):
    url = 'https://www.alphaquery.com/stock/aapl/earnings-history'
    driver = get_stealth_driver()
    driver.get(url)

    time.sleep(3)

    soup = BeautifulSoup(driver.page_source, 'html.parser')
    driver.quit()

    table = soup.find('table', class_='table')
    if not table:
        print("No table found.")
        return {}

    rows = table.find_all('tr')
    print(f"Found {len(rows)} rows")

    matched_dict = {}

    for row in rows:
        tds = row.find_all('td')
        if not tds:
            continue
        row_date = tds[0].text.strip()
        if row_date in target_dates:
            matched_dict[row_date] = [td.text.strip() for td in tds]

    return matched_dict

def pull_and_scrape():
    # Load original CSV
    df = pd.read_csv('transcripts.csv')

    # Convert date format to yyyy-mm-dd
    df['date'] = pd.to_datetime(df['date'], format='%m/%d/%Y').dt.strftime('%Y-%m-%d')

    # Scrape data
    target_dates = set(df['date'])
    scraped = scrape_expectations(target_dates)

    # Merge scraped results with original rows
    combined_rows = []
    for _, row in df.iterrows():
        date = row['date']
        if date in scraped:
            combined = row.to_list() + scraped[date]
            combined_rows.append(combined)

    if combined_rows:
        # Build final headers
        original_headers = df.columns.tolist()
        ### REMOVE BELOW ###
        aq_headers = ['AQ Date', 'Actual EPS', 'Consensus EPS', 'Surprise', 'EPS % Surprise',
                      'Actual Revenue', 'Consensus Revenue', 'Revenue Surprise', 'Revenue % Surprise']
        all_headers = original_headers + aq_headers[:len(combined_rows[0]) - len(original_headers)]

        output_df = pd.DataFrame(combined_rows, columns=all_headers)
        output_df.to_csv('matched_transcripts_with_expectations.csv', index=False)
        print(f"Saved {len(combined_rows)} matched rows to 'matched_transcripts_with_expectations.csv'.")
    else:
        print("No matching rows found.")

if __name__ == '__main__':
    pull_and_scrape()




# def scrape_expectations(target_dates):
#     url = 'https://www.alphaquery.com/stock/aapl/earnings-history'
#     driver = get_stealth_driver()
#     driver.get(url)

#     # Wait for JS to render (could use WebDriverWait for better control)
#     time.sleep(3)

#     soup = BeautifulSoup(driver.page_source, 'html.parser')
#     driver.quit()

#     table = soup.find('table', class_='table')
#     if not table:
#         print("No table found.")
#         return []

#     rows = table.find_all('tr')
#     print(f"Found {len(rows)} rows")

#     matched_rows = []

#     for row in rows:
#         tds = row.find_all('td')
#         print(tds)
#         if tds:
#             row_date = tds[0].text.strip()
#             if row_date in target_dates:
#                 matched_rows.append([td.text.strip() for td in tds])

#     return matched_rows

# def pull_and_scrape():
#     df = pd.read_csv('transcripts.csv')
#     df['date'] = pd.to_datetime(df['date'], format='%m/%d/%Y').dt.strftime('%Y-%m-%d')

#     target_dates = set(df['date'].astype(str).str.strip())  # Ensure string and no trailing whitespace

#     matched_rows = scrape_expectations(target_dates)

#     if matched_rows:
#         headers = ['Date', 'Actual EPS', 'Consensus EPS', 'Surprise', 'EPS % Surprise', 'Actual Revenue', 'Consensus Revenue', 'Revenue Surprise', 'Revenue % Surprise']
#         with open('matched_earnings.csv', 'w', newline='') as f:
#             writer = csv.writer(f)
#             writer.writerow(headers[:len(matched_rows[0])])  # Trim header if fewer cols
#             writer.writerows(matched_rows)
#         print(f"Saved {len(matched_rows)} matched rows to 'matched_earnings.csv'")
#     else:
#         print("No matching rows found.")

# if __name__ == '__main__':
#     pull_and_scrape()
