import pandas as pd
import joblib

# Load trained model
model = joblib.load("trained_model.pkl")

# Load new sample CSV
new_data = pd.read_csv("clinical_sam.csv")

# Keep sample_id separately
sample_ids = new_data['sample_id'].astype(str).str.strip().str.upper()
new_data = new_data.drop(columns=['sample_id'], errors='ignore')

# Keep only numeric columns
X_new = new_data.select_dtypes(include=['float64', 'int64'])

# Align columns with model
expected_features = getattr(model, "feature_names_in_", X_new.columns)
X_new = X_new.reindex(columns=expected_features, fill_value=0)

# Predict
y_pred = model.predict(X_new)

# Map numeric predictions to readable disease names
DISEASE_MAP = {0: "Healthy", 1: "Diabetes", 2: "CVD", 3: "CKD", 4: "COPD"}
predicted_disease = [DISEASE_MAP.get(int(x), "Unknown") for x in y_pred]

# Create result dataframe
results = pd.DataFrame({
    'sample_id': sample_ids,
    'predicted_disease': predicted_disease
})

# Save predictions
results.to_csv("new_sample_predictions.csv", index=False)

# Print results
print("✅ Prediction complete! Here are the results:")
print(results)