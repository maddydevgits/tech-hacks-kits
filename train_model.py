import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib
import os

def create_sample_data():
    """Create sample pre-eclampsia data based on medical research"""
    np.random.seed(42)
    n_samples = 1000
    
    # Generate synthetic data based on known risk factors
    data = {
        'age': np.random.normal(28, 6, n_samples),  # Maternal age
        'systolic_bp': np.random.normal(120, 15, n_samples),  # Systolic blood pressure
        'diastolic_bp': np.random.normal(80, 10, n_samples),  # Diastolic blood pressure
        'protein_urine': np.random.normal(0.1, 0.3, n_samples),  # Protein in urine (g/24h)
        'weight_gain': np.random.normal(12, 4, n_samples),  # Weight gain during pregnancy (kg)
        'gestational_age': np.random.normal(35, 4, n_samples),  # Gestational age (weeks)
        'platelet_count': np.random.normal(250, 50, n_samples),  # Platelet count (x10^9/L)
        'liver_enzymes': np.random.normal(25, 10, n_samples),  # Liver enzymes (ALT)
        'headache_severity': np.random.randint(0, 4, n_samples),  # Headache severity (0-3)
        'vision_problems': np.random.randint(0, 2, n_samples),  # Vision problems (0-1)
        'swelling_severity': np.random.randint(0, 3, n_samples),  # Swelling severity (0-2)
        'first_pregnancy': np.random.randint(0, 2, n_samples),  # First pregnancy (0-1)
        'family_history': np.random.randint(0, 2, n_samples),  # Family history of pre-eclampsia (0-1)
        'diabetes': np.random.randint(0, 2, n_samples),  # Pre-existing diabetes (0-1)
        'hypertension': np.random.randint(0, 2, n_samples),  # Pre-existing hypertension (0-1)
    }
    
    df = pd.DataFrame(data)
    
    # Create target variable based on medical criteria
    # Pre-eclampsia typically involves: high BP (>140/90), proteinuria, and other symptoms
    pre_eclampsia_risk = (
        (df['systolic_bp'] > 140) | (df['diastolic_bp'] > 90) |
        (df['protein_urine'] > 0.3) |
        (df['headache_severity'] >= 2) |
        (df['vision_problems'] == 1) |
        (df['platelet_count'] < 150) |
        (df['liver_enzymes'] > 40)
    ).astype(int)
    
    # Add some randomness to make it more realistic
    noise = np.random.random(n_samples) < 0.1
    pre_eclampsia_risk = pre_eclampsia_risk ^ noise
    
    df['pre_eclampsia'] = pre_eclampsia_risk
    
    return df

def train_model():
    """Train and save the pre-eclampsia prediction model"""
    print("Creating sample dataset...")
    df = create_sample_data()
    
    print("Dataset shape:", df.shape)
    print("Pre-eclampsia cases:", df['pre_eclampsia'].sum())
    print("Pre-eclampsia rate:", df['pre_eclampsia'].mean())
    
    # Prepare features and target
    feature_columns = [col for col in df.columns if col != 'pre_eclampsia']
    X = df[feature_columns]
    y = df['pre_eclampsia']
    
    # Split the data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scale the features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train Random Forest model
    print("Training Random Forest model...")
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2
    )
    
    model.fit(X_train_scaled, y_train)
    
    # Make predictions
    y_pred = model.predict(X_test_scaled)
    
    # Evaluate model
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Model Accuracy: {accuracy:.3f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    
    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': feature_columns,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\nFeature Importance:")
    print(feature_importance)
    
    # Save model and scaler
    os.makedirs('models', exist_ok=True)
    joblib.dump(model, 'models/pre_eclampsia_model.pkl')
    joblib.dump(scaler, 'models/scaler.pkl')
    joblib.dump(feature_columns, 'models/feature_columns.pkl')
    
    print("\nModel saved successfully!")
    return model, scaler, feature_columns

if __name__ == "__main__":
    train_model()
