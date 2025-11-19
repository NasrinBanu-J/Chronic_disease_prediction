import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
import joblib

# Load dataset
data = pd.read_csv("dna_clinical_dataset.csv")

# Target column
target_col = "disease_binary"

# Drop non-numeric or identifier columns
data = data.drop(columns=["sample_id"], errors="ignore")

# Select only numeric columns
numeric_data = data.select_dtypes(include=["number"])

# Ensure target column is kept even if it's not numeric
if target_col not in numeric_data.columns:
    numeric_data[target_col] = data[target_col]

# Split features and target
X = numeric_data.drop(columns=[target_col])
y = numeric_data[target_col]

# Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Train model
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)
print("✅ Accuracy:", accuracy_score(y_test, y_pred))
print("\n📊 Classification Report:\n", classification_report(y_test, y_pred))

# Save model
joblib.dump(model, "trained_model.pkl")
print("\n✅ Model training complete. Model saved as 'trained_model.pkl'")
