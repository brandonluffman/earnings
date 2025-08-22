import yfinance as yf
import pandas as pd

ticker = yf.Ticker("AAPL")

df = pd.read_csv('../data/transcripts.csv')
dates = pd.to_datetime(df['date'])


all_prices = []
for date in dates:
    print(date)
    start_date = date
    end_date = date+pd.Timedelta(days=2)
    hist = ticker.history(start=start_date, end=end_date)
    if hist.empty:
        print(f'No Price Data for {date}')
        continue
    hist = hist.copy()
    hist['earnings_call_date'] = date.strftime('%Y-%m-%d')
    print(hist)
    all_prices.append(hist)

combined = pd.concat(all_prices)
combined.reset_index(inplace=True)
combined.to_csv('../data/prices.csv', index=False)
print('Saved all data...')