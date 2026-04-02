"""
AI Crop Recommendation Engine.
Trains a RandomForest model on the crop dataset with proper
train/test split, evaluation metrics, and feature importance.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os
import json

MODEL_PATH = "models/crop_model.pkl"
SCALER_PATH = "models/scaler.pkl"
ENCODER_PATH = "models/encoder.pkl"
META_PATH = "models/metadata.json"

FEATURE_NAMES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

# Crop knowledge base for advisory generation
CROP_INFO = {
    "Rice":       {"season": "Kharif", "water": "High", "soil": "Clay/Loamy", "duration": "120-150 days", "spacing": "20x15 cm"},
    "Wheat":      {"season": "Rabi", "water": "Medium", "soil": "Loamy/Clay Loam", "duration": "110-130 days", "spacing": "22.5x5 cm"},
    "Maize":      {"season": "Kharif/Rabi", "water": "Medium", "soil": "Sandy Loam", "duration": "90-120 days", "spacing": "60x20 cm"},
    "Cotton":     {"season": "Kharif", "water": "Medium", "soil": "Black/Alluvial", "duration": "150-180 days", "spacing": "90x60 cm"},
    "Sugarcane":  {"season": "Feb-Mar", "water": "High", "soil": "Loamy/Clay", "duration": "12-18 months", "spacing": "90x30 cm"},
    "Millet":     {"season": "Kharif", "water": "Low", "soil": "Sandy/Loamy", "duration": "65-90 days", "spacing": "45x15 cm"},
    "Groundnut":  {"season": "Kharif/Summer", "water": "Low-Medium", "soil": "Sandy Loam", "duration": "100-130 days", "spacing": "30x10 cm"},
    "Tomato":     {"season": "Year-round", "water": "Medium", "soil": "Loamy/Sandy Loam", "duration": "60-90 days", "spacing": "60x45 cm"},
    "Banana":     {"season": "Year-round", "water": "High", "soil": "Rich Loamy", "duration": "9-12 months", "spacing": "1.8x1.8 m"},
    "Coconut":    {"season": "Jun-Sep", "water": "High", "soil": "Laterite/Sandy", "duration": "6-10 years (first yield)", "spacing": "7.5x7.5 m"},
    "Turmeric":   {"season": "Jun-Jul", "water": "Medium-High", "soil": "Sandy/Clay Loam", "duration": "7-9 months", "spacing": "45x15 cm"},
    "Chilli":     {"season": "Jun-Jul/Jan-Feb", "water": "Medium", "soil": "Loamy/Sandy Loam", "duration": "90-120 days", "spacing": "60x45 cm"},
}


class CropRecommender:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.encoder = None
        self.feature_importances = {}
        self.accuracy = 0.0
        self.is_trained = False

    def train(self, csv_path="dataset.csv"):
        """Train the model on crop recommendation dataset."""
        df = pd.read_csv(csv_path)

        X = df[FEATURE_NAMES]
        y = df["label"]

        # Encode labels
        self.encoder = LabelEncoder()
        y_encoded = self.encoder.fit_transform(y)

        # Scale features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)

        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
        )

        # Train Random Forest
        self.model = RandomForestClassifier(
            n_estimators=150,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X_train, y_train)

        # Evaluate
        y_pred = self.model.predict(X_test)
        self.accuracy = accuracy_score(y_test, y_pred)

        # Feature importances
        importances = self.model.feature_importances_
        self.feature_importances = dict(zip(FEATURE_NAMES, [round(float(x), 4) for x in importances]))

        self.is_trained = True

        # Save models
        os.makedirs("models", exist_ok=True)
        joblib.dump(self.model, MODEL_PATH)
        joblib.dump(self.scaler, SCALER_PATH)
        joblib.dump(self.encoder, ENCODER_PATH)
        metadata = {
            "accuracy": round(self.accuracy, 4),
            "feature_importances": self.feature_importances,
            "n_classes": len(self.encoder.classes_),
            "classes": list(self.encoder.classes_),
            "n_samples": len(df)
        }
        with open(META_PATH, "w") as f:
            json.dump(metadata, f, indent=2)

        return metadata

    def load(self):
        """Load pre-trained model from disk."""
        if os.path.exists(MODEL_PATH):
            self.model = joblib.load(MODEL_PATH)
            self.scaler = joblib.load(SCALER_PATH)
            self.encoder = joblib.load(ENCODER_PATH)
            with open(META_PATH, "r") as f:
                meta = json.load(f)
            self.accuracy = meta["accuracy"]
            self.feature_importances = meta["feature_importances"]
            self.is_trained = True
            return True
        return False

    def predict(self, N, P, K, temperature, humidity, ph, rainfall):
        """
        Predict crop + confidence scores for given soil/climate params.
        Returns top 3 recommendations with probabilities.
        """
        if not self.is_trained:
            return None

        input_df = pd.DataFrame([[N, P, K, temperature, humidity, ph, rainfall]], columns=FEATURE_NAMES)
        input_scaled = self.scaler.transform(input_df)

        # Get probabilities for all classes
        probs = self.model.predict_proba(input_scaled)[0]
        class_names = self.encoder.classes_

        # Top 3 predictions
        top_indices = np.argsort(probs)[::-1][:3]
        recommendations = []
        for idx in top_indices:
            crop_name = class_names[idx]
            confidence = round(float(probs[idx]) * 100, 1)
            info = CROP_INFO.get(crop_name, {})
            recommendations.append({
                "crop": crop_name,
                "confidence": confidence,
                "season": info.get("season", "N/A"),
                "water_need": info.get("water", "N/A"),
                "soil_type": info.get("soil", "N/A"),
                "duration": info.get("duration", "N/A"),
                "spacing": info.get("spacing", "N/A"),
            })

        return recommendations

    def get_soil_health_score(self, N, P, K, ph):
        """Calculate a soil health score 0-100 based on nutrient levels."""
        # Ideal ranges (generalized)
        n_score = min(N / 80, 1.0) * 100 if N <= 120 else max(0, (200 - N) / 80) * 100
        p_score = min(P / 45, 1.0) * 100 if P <= 70 else max(0, (110 - P) / 40) * 100
        k_score = min(K / 40, 1.0) * 100 if K <= 60 else max(0, (100 - K) / 40) * 100

        # pH: ideal 6.0-7.0
        if 6.0 <= ph <= 7.0:
            ph_score = 100
        elif 5.5 <= ph < 6.0 or 7.0 < ph <= 7.5:
            ph_score = 75
        elif 5.0 <= ph < 5.5 or 7.5 < ph <= 8.0:
            ph_score = 50
        else:
            ph_score = 25

        overall = (n_score * 0.3 + p_score * 0.25 + k_score * 0.25 + ph_score * 0.2)
        return {
            "overall": round(overall, 1),
            "nitrogen": round(n_score, 1),
            "phosphorus": round(p_score, 1),
            "potassium": round(k_score, 1),
            "ph": round(ph_score, 1),
        }

    def generate_advisory(self, crop, N, P, K, temperature, humidity, ph, rainfall):
        """Generate context-aware farming advisory based on conditions."""
        advisories = []
        info = CROP_INFO.get(crop, {})

        # NPK advisories
        if N < 40:
            advisories.append({
                "type": "warning",
                "icon": "nitrogen",
                "title": "Low Nitrogen",
                "text": f"Nitrogen at {N} is below optimal for {crop}. Apply urea (46-0-0) at 50kg/acre or incorporate green manure crops."
            })
        elif N > 140:
            advisories.append({
                "type": "alert",
                "icon": "nitrogen",
                "title": "Excess Nitrogen",
                "text": f"N={N} is high. Excess nitrogen causes leaf burn and groundwater contamination. Reduce fertilizer application."
            })

        if P < 25:
            advisories.append({
                "type": "warning",
                "icon": "phosphorus",
                "title": "Low Phosphorus",
                "text": f"Phosphorus at {P} is low. Apply DAP (18-46-0) or bone meal to improve root development for {crop}."
            })

        if K < 20:
            advisories.append({
                "type": "warning",
                "icon": "potassium",
                "title": "Low Potassium",
                "text": f"Potassium at {K} is deficient. Apply MOP (0-0-60) at 30kg/acre to improve disease resistance."
            })

        # Temperature advisories
        if temperature > 35:
            advisories.append({
                "type": "alert",
                "icon": "temperature",
                "title": "Heat Stress Risk",
                "text": f"Temperature {temperature}°C is high. Use shade nets, mulching, and increase irrigation frequency for {crop}."
            })
        elif temperature < 15:
            advisories.append({
                "type": "warning",
                "icon": "temperature",
                "title": "Cold Stress Risk",
                "text": f"Temperature {temperature}°C may cause frost damage. Consider row covers or delayed planting."
            })

        # Humidity & disease risk
        if humidity > 85:
            advisories.append({
                "type": "alert",
                "icon": "humidity",
                "title": "Fungal Disease Risk",
                "text": f"Humidity at {humidity}% creates ideal conditions for fungal infections. Apply preventive fungicide and ensure proper spacing."
            })

        # pH advisory
        if ph < 5.5:
            advisories.append({
                "type": "warning",
                "icon": "ph",
                "title": "Acidic Soil",
                "text": f"pH {ph} is acidic. Apply agricultural lime at 2-4 tonnes/hectare to raise pH to 6.0-6.5 for better nutrient uptake."
            })
        elif ph > 7.8:
            advisories.append({
                "type": "warning",
                "icon": "ph",
                "title": "Alkaline Soil",
                "text": f"pH {ph} is alkaline. Apply gypsum or sulfur amendments to lower pH. Iron and zinc deficiency likely."
            })

        # Rainfall
        if rainfall < 50 and info.get("water") in ["High", "Medium-High"]:
            advisories.append({
                "type": "alert",
                "icon": "rainfall",
                "title": "Insufficient Rainfall",
                "text": f"Rainfall {rainfall}mm is insufficient for {crop} (needs {info.get('water', '')} water). Setup drip irrigation immediately."
            })

        # General crop info
        advisories.append({
            "type": "info",
            "icon": "crop",
            "title": f"{crop} Growing Guide",
            "text": f"Season: {info.get('season', 'N/A')} | Duration: {info.get('duration', 'N/A')} | Spacing: {info.get('spacing', 'N/A')} | Soil: {info.get('soil', 'N/A')}"
        })

        return advisories


# Singleton instance
recommender = CropRecommender()
