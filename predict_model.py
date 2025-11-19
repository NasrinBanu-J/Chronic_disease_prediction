import pandas as pd
import joblib

# Load the trained model
model = joblib.load("trained_model.pkl")

# Load the dataset again (or new unseen data)
data = pd.read_csv("dna_clinical_dataset.csv")

# Drop non-numeric / ID columns (same preprocessing as training)
data = data.drop(columns=["sample_id"], errors="ignore")
numeric_data = data.select_dtypes(include=["number"])

# Choose the same target column
target_col = "disease_binary"

# Separate features
X = numeric_data.drop(columns=[target_col])

# Predict
predictions = model.predict(X)

# Add predictions to dataframe
data["predicted_disease"] = predictions

# Save predictions to a new CSV file
data.to_csv("predicted_results.csv", index=False)

print("✅ Predictions saved to 'predicted_results.csv'")
print(data[["disease_binary", "predicted_disease"]].head())
