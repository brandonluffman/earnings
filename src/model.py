import pandas as pd
import numpy as np
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import sys 
from sklearn.linear_model import RidgeCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score


### Text Embedding ###



df = pd.read_csv('../data/transcripts.csv')

# vectorizer = TfidfVectorizer(max_features=100)
vectorizer = joblib.load('tfidf_vectorizer.pkl')
text_embeddings = vectorizer.fit_transform(df['cleaned_transcript']).toarray()



### Model Selection ###



# features = ['eps_surprise','transcript_polarity','transcript_subjectivity', 'quarter', 'year']
features = ['eps_surprise','transcript_subjectivity', 'quarter', 'year', 'finbert_polarity']

df[['1d_pct_change', 'eps_surprise','transcript_subjectivity', 'finbert_polarity']] = df[['1d_pct_change', 'eps_surprise','transcript_subjectivity', 'finbert_polarity']].round(4)
df['quarter'] = df['quarter'].str.replace('Q', '').astype(int)
df['year'] = df['year'].astype(int)
df['target_binary'] = (df['1d_pct_change'] > 0).astype(int)

X_structured = df[features].values
X = np.hstack([X_structured, text_embeddings])
# y = df["1d_pct_change"].values
y = df["target_binary"].values



### Sort by time-based split ###


df["date"] = pd.to_datetime(df['date'])
df.sort_values('date', inplace=True)


### Split into train and test ###


train_size = int(0.8 * len(df))
X_train, X_test = X[:train_size], X[train_size:]
y_train, y_test = y[:train_size], y[train_size:]


### Model Training ###

# alphas = np.logspace(-3,3,20)
# model = RidgeCV(alphas=alphas, cv=5)
# model.fit(X_train, y_train)
# y_pred = model.predict(X_test)

model = LogisticRegression(max_iter=500)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
y_prob = model.predict_proba(X_test)[:, 1]

### Metrics & Evaluation ###


# mae = mean_absolute_error(y_test, y_pred)
# r2 = r2_score(y_test, y_pred)

# print(f"\n Test MAE: {mae:.4f}")
# print(f' Test R^2: {r2:.4f}')

print('Accuracy', accuracy_score(y_test, y_pred))
print('F1 Score', f1_score(y_test, y_pred))
print('ROC AUC', roc_auc_score(y_test, y_pred))

print(np.unique(y_pred, return_counts=True))
print(y_train.sum(), len(y_train) - y_train.sum())
print(y_test.sum(), len(y_test) - y_test.sum())


### Save Model ###

# joblib.dump(vectorizer, 'tfidf_vectorizer.pkl')
joblib.dump(model, 'best_model_logregression.pkl')
sys.exit(0)