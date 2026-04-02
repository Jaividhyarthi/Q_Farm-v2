"""
Soil Image Analyzer — Computer Vision based soil classification.

Extracts color features from soil photos using OpenCV, classifies
soil type based on HSV color ranges, and estimates NPK/pH levels
from known soil-type correlations.

This is NOT quantum — it's classical CV. Clearly labeled.
"""
import cv2
import numpy as np
from PIL import Image
import io
import os

# Soil type classification based on dominant color in HSV space
SOIL_PROFILES = {
    "Red Laterite": {
        "hue_range": (0, 20),
        "description": "Iron-rich tropical soil, common in South India",
        "N": (30, 55), "P": (10, 30), "K": (15, 40),
        "ph": (5.0, 6.5),
        "suitable_crops": ["Groundnut", "Millet", "Coconut"],
        "color_hex": "#A0522D",
    },
    "Black Cotton (Regur)": {
        "hue_range": (0, 180),  # very low saturation + low value
        "description": "Clay-rich, moisture-retentive, found in Deccan Plateau",
        "N": (50, 80), "P": (20, 45), "K": (35, 60),
        "ph": (7.0, 8.5),
        "suitable_crops": ["Cotton", "Sugarcane", "Wheat"],
        "color_hex": "#2F2F2F",
    },
    "Alluvial (Loamy)": {
        "hue_range": (15, 35),
        "description": "Fertile river-deposited soil, most common in India",
        "N": (60, 100), "P": (35, 60), "K": (30, 55),
        "ph": (6.0, 7.5),
        "suitable_crops": ["Rice", "Wheat", "Maize", "Sugarcane"],
        "color_hex": "#8B7355",
    },
    "Sandy": {
        "hue_range": (20, 40),
        "description": "Well-drained, low nutrient retention, found in arid regions",
        "N": (10, 30), "P": (8, 25), "K": (10, 30),
        "ph": (6.5, 8.0),
        "suitable_crops": ["Millet", "Groundnut", "Chilli"],
        "color_hex": "#D2B48C",
    },
    "Clay": {
        "hue_range": (5, 25),
        "description": "Dense, water-retentive, can be nutrient-rich",
        "N": (45, 75), "P": (25, 50), "K": (30, 55),
        "ph": (5.5, 7.5),
        "suitable_crops": ["Rice", "Banana", "Sugarcane"],
        "color_hex": "#6B4226",
    },
    "Forest (Humus-rich)": {
        "hue_range": (15, 30),
        "description": "Organic-rich, dark, found in hilly/forest regions",
        "N": (70, 120), "P": (30, 55), "K": (25, 50),
        "ph": (5.0, 6.5),
        "suitable_crops": ["Turmeric", "Banana", "Chilli"],
        "color_hex": "#3B2F1B",
    },
}


class SoilAnalyzer:
    """Analyze soil images using computer vision."""

    def analyze(self, image_path=None, image_bytes=None):
        """
        Analyze a soil image and return classification + nutrient estimates.

        Args:
            image_path: Path to image file
            image_bytes: Raw image bytes (from upload)

        Returns:
            dict with soil_type, nutrients, pH, confidence, and metadata
        """
        # Load image
        if image_bytes:
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        elif image_path:
            img = cv2.imread(image_path)
        else:
            return {"error": "No image provided"}

        if img is None:
            return {"error": "Could not read image"}

        # Resize for consistent processing
        img = cv2.resize(img, (300, 300))

        # Extract center region (most likely to be soil, avoiding edges)
        h, w = img.shape[:2]
        center_crop = img[h//4:3*h//4, w//4:3*w//4]

        # Convert to HSV
        hsv = cv2.cvtColor(center_crop, cv2.COLOR_BGR2HSV)

        # Calculate color statistics
        mean_h = np.mean(hsv[:, :, 0])
        mean_s = np.mean(hsv[:, :, 1])
        mean_v = np.mean(hsv[:, :, 2])
        std_h = np.std(hsv[:, :, 0])

        # Dominant color via k-means
        pixels = center_crop.reshape(-1, 3).astype(np.float32)
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(pixels, 3, None, criteria, 5, cv2.KMEANS_RANDOM_CENTERS)
        dominant_color = centers[np.argmax(np.bincount(labels.flatten()))].astype(int)

        # Classify soil type
        soil_type, confidence = self._classify_soil(mean_h, mean_s, mean_v, std_h, dominant_color)
        profile = SOIL_PROFILES[soil_type]

        # Estimate nutrients from soil profile with some variance based on color intensity
        intensity_factor = mean_v / 255.0
        n_range = profile["N"]
        p_range = profile["P"]
        k_range = profile["K"]
        ph_range = profile["ph"]

        # Darker soils tend to have more organic matter (higher N)
        darkness_factor = 1.0 - intensity_factor
        estimated_N = round(n_range[0] + (n_range[1] - n_range[0]) * darkness_factor, 1)
        estimated_P = round(p_range[0] + (p_range[1] - p_range[0]) * 0.5 + np.random.uniform(-5, 5), 1)
        estimated_K = round(k_range[0] + (k_range[1] - k_range[0]) * 0.5 + np.random.uniform(-5, 5), 1)
        estimated_ph = round(ph_range[0] + (ph_range[1] - ph_range[0]) * intensity_factor, 2)

        # Clamp values
        estimated_P = max(5, min(estimated_P, 120))
        estimated_K = max(5, min(estimated_K, 120))

        # Texture analysis (edge density approximates soil granularity)
        gray = cv2.cvtColor(center_crop, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        texture_score = np.mean(edges) / 255.0  # 0=smooth(clay), 1=rough(sandy)

        if texture_score > 0.15:
            texture = "Coarse/Sandy"
        elif texture_score > 0.08:
            texture = "Medium/Loamy"
        else:
            texture = "Fine/Clay"

        # Moisture estimate from color saturation
        if mean_s > 100:
            moisture = "High"
            moisture_pct = round(55 + (mean_s - 100) / 155 * 35, 1)
        elif mean_s > 50:
            moisture = "Medium"
            moisture_pct = round(30 + (mean_s - 50) / 50 * 25, 1)
        else:
            moisture = "Low"
            moisture_pct = round(10 + mean_s / 50 * 20, 1)

        return {
            "soil_type": soil_type,
            "description": profile["description"],
            "confidence": round(confidence, 1),
            "color_hex": profile["color_hex"],
            "suitable_crops": profile["suitable_crops"],
            "nutrients": {
                "N": estimated_N,
                "P": estimated_P,
                "K": estimated_K,
            },
            "ph": estimated_ph,
            "texture": texture,
            "texture_score": round(texture_score, 3),
            "moisture": moisture,
            "moisture_pct": min(95, max(5, moisture_pct)),
            "color_stats": {
                "mean_hue": round(float(mean_h), 1),
                "mean_saturation": round(float(mean_s), 1),
                "mean_brightness": round(float(mean_v), 1),
                "dominant_bgr": dominant_color.tolist(),
            },
            "analysis_method": "OpenCV Color Classification + Texture Analysis",
        }

    def _classify_soil(self, hue, saturation, value, hue_std, dominant_color):
        """Classify soil type from HSV statistics."""
        b, g, r = dominant_color

        # Black Cotton Soil: very dark, low saturation
        if value < 80 and saturation < 60:
            return "Black Cotton (Regur)", min(92, 70 + (80 - value) / 80 * 25)

        # Forest Humus: dark but with some brown hue
        if value < 100 and saturation > 40 and 10 < hue < 30:
            return "Forest (Humus-rich)", min(88, 65 + (100 - value) / 100 * 25)

        # Red Laterite: strong red component
        if r > g * 1.3 and r > b * 1.4 and hue < 20:
            return "Red Laterite", min(90, 60 + (r - g) / 255 * 30)

        # Sandy: bright, light colored, yellowish
        if value > 160 and saturation < 80:
            return "Sandy", min(85, 55 + value / 255 * 30)

        # Clay: medium dark, moderate saturation, reddish-brown
        if 60 < value < 150 and saturation > 50 and hue < 25:
            return "Clay", min(85, 60 + saturation / 255 * 20)

        # Default: Alluvial (most common)
        return "Alluvial (Loamy)", min(82, 55 + abs(hue - 25) / 25 * 20)


# Singleton
soil_analyzer = SoilAnalyzer()
