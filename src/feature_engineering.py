import pandas as pd
from textblob import TextBlob
from transformers import pipeline



# df_prices = pd.read_csv('../data/prices.csv')

### 1 Day Price Difference ###
# df_prices['Date'] = pd.to_datetime(df_prices['Date'])
# df_prices['earnings_call_date'] = pd.to_datetime(df_prices['earnings_call_date'])

# df_prices = df_prices.sort_values('Date')

# print(df_prices.head(5))

# def get_pct_change(group):
#     earnings_close = group.iloc[0]['Close']
#     next_day_close = group.iloc[1]['Close']

#     pct_change = (next_day_close - earnings_close)/earnings_close
#     return pd.Series({'1d_pct_change': pct_change})

# df_pct_change = df_prices.groupby('earnings_call_date').apply(get_pct_change).reset_index()

# df_main = pd.read_csv('../data/transcripts.csv')
# # df_main.rename(columns={'date': 'earnings_call_date'}, inplace=True)
# df_main['date'] = pd.to_datetime(df_main['date'])
# df_pct_change['earnings_call_date'] = pd.to_datetime(df_pct_change['earnings_call_date'])

# df_merged = df_main.merge(
#     df_pct_change[['earnings_call_date', '1d_pct_change']],
#     left_on='date',
#     right_on='earnings_call_date',
#     how='left'
# )
# print(df_merged)

# df_merged.drop(columns='earnings_call_date', inplace=True)

# df_merged.to_csv('../data/transcripts.csv')



### Calculate Earnings Surprise ###

df_main = pd.read_csv('../data/transcripts.csv')


# df_main['Estimated EPS'] = (
#     df_main['Estimated EPS']
#     .astype(str)
#     .str.replace('$', '', regex=False)
#     .str.strip()
# )


# df_main['Actual EPS'] = (
#     df_main['Actual EPS']
#     .astype(str)
#     .str.replace('$', '', regex=False)
#     .str.strip()
# )
# estimated = pd.to_numeric(df_main['Estimated EPS'], errors="coerce")
# actual = pd.to_numeric(df_main['Actual EPS'], errors="coerce")

# df_main['eps_surprise'] = (actual - estimated)/estimated

# df_main.to_csv('../data/transcripts.csv', index=False)








### Preprocess Transcript ###

# import re
# import nltk
# from nltk.corpus import stopwords
# from nltk.stem import WordNetLemmatizer

# nltk.download('stopwords')
# nltk.download('wordnet')


# stop_words = set(stopwords.words('english'))
# lemmatizer = WordNetLemmatizer()


# fillers = ['uh', 'um', 'you know', 'like', 'so', 'actually', 'basically', 'right', 'i mean']



# def clean_transcript(transcript):
#     ### Lowercase text
#     transcript = str(transcript).lower()
#     ###  Remove filler words
#     for filler in fillers:
#         transcript = re.sub(r'\b' + re.escape(filler) + r'\b', '', transcript)

#     transcript = re.sub(r'[^\w\s]', '', transcript)

#     tokens = transcript.split()

#     tokens = [lemmatizer.lemmatize(word) for word in tokens if word not in stop_words]

#     return ' '.join(tokens)

# df_main['cleaned_transcript'] = df_main['transcript'].apply(clean_transcript)


# print(df_main['cleaned_transcript'])

# df_main.to_csv('../data/transcripts.csv', index=False)







### Sentiment Scores from Transcript ###


# df_main['transcript_polarity'] = df_main['cleaned_transcript'].apply(lambda x: TextBlob(str(x)).sentiment.polarity)
# df_main['transcript_subjectivity'] = df_main['cleaned_transcript'].apply(lambda x: TextBlob(str(x)).sentiment.subjectivity)

# print(df_main['transcript_polarity'])
# print(df_main.head())


# df_main.to_csv('../data/transcripts.csv')

# df_main.drop(columns=['Unnamed: 0', 'transcript_polarity', 'transcript_subjectivity'], inplace=True)

sentiment_pipeline = pipeline(
    "sentiment-analysis", 
    model="ProsusAI/finbert"
    )
df_main[['finbert_label', 'finbert_score']] = df_main['cleaned_transcript'].apply(
    lambda text: pd.Series(sentiment_pipeline(text[:512])[0])
)

label_map = {'positive': 1, 'neutral': 0, 'negative': -1}
df_main['finbert_polarity'] = df_main['finbert_label'].map(label_map) * df_main['finbert_score']

df_main.to_csv('../data/transcripts.csv', index=False)

