# Pre-eclampsia Disease Detector

A Python Flask web application that uses machine learning to assess the risk of pre-eclampsia in pregnant women. The application features a modern, responsive UI built with Tailwind CSS.

## Features

- **AI-Powered Risk Assessment**: Uses a Random Forest classifier trained on medical data
- **Real-time MAX30102 Sensor Dashboard**: Live monitoring of physiological data from ESP32
  - Heart rate monitoring (BPM)
  - Blood oxygen saturation (SpO2)
  - Body temperature readings
  - Real-time charts and trends
  - WebSocket-based live updates
- **Comprehensive Input Form**: Collects relevant medical information including:
  - Basic demographics (age, gestational age)
  - Blood pressure measurements
  - Laboratory values (protein in urine, platelet count, liver enzymes)
  - Symptom severity ratings
  - Medical history factors
- **Real-time Results**: Provides instant risk assessment with confidence levels
- **Medical Recommendations**: Suggests appropriate actions based on risk level
- **Responsive Design**: Modern UI with Tailwind CSS
- **Educational Content**: Detailed information about pre-eclampsia
- **ESP32 Integration**: Hardware sensor support with Arduino code

## Installation

1. **Clone or download the project**
2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Train the machine learning model** (if not already done):
   ```bash
   python train_model.py
   ```

4. **Run the Flask application**:
   ```bash
   python app.py
   ```

5. **Open your browser** and navigate to `http://localhost:4004`

## ESP32 MAX30102 Setup

For real-time sensor monitoring:

1. **Hardware Setup**: Connect MAX30102 sensor to ESP32 (see `ESP32_Setup_Instructions.md`)
2. **Arduino Code**: Upload `esp32_max30102_simple.ino` to your ESP32
3. **Configure WiFi**: Update WiFi credentials and server IP in the Arduino code
4. **View Dashboard**: Navigate to `http://localhost:4004/dashboard` for live sensor data

## Project Structure

```
tech-hacks/
├── app.py                 # Main Flask application
├── train_model.py         # Machine learning model training
├── requirements.txt       # Python dependencies
├── models/               # Trained ML models
│   ├── pre_eclampsia_model.pkl
│   ├── scaler.pkl
│   └── feature_columns.pkl
├── templates/            # HTML templates
│   ├── base.html
│   ├── index.html
│   └── about.html
└── static/              # Static files (CSS, JS)
    ├── css/
    └── js/
```

## How It Works

1. **Data Collection**: The application collects medical information through a comprehensive form
2. **Feature Processing**: Input data is processed and scaled using the trained scaler
3. **Risk Prediction**: The Random Forest model predicts pre-eclampsia risk
4. **Results Display**: Results are presented with confidence levels and recommendations

## Model Performance

- **Accuracy**: ~90.5%
- **Algorithm**: Random Forest Classifier
- **Features**: 15 medical indicators
- **Training Data**: 1000 synthetic samples based on medical research

## Important Disclaimer

⚠️ **This tool is for educational purposes only and should not replace professional medical advice.**

- Always consult with qualified healthcare providers
- Seek immediate medical attention for severe symptoms
- The model is trained on synthetic data and may not reflect real-world accuracy

## Technology Stack

- **Backend**: Python Flask
- **Machine Learning**: scikit-learn, pandas, numpy
- **Frontend**: HTML5, Tailwind CSS (CDN), JavaScript
- **Icons**: Font Awesome
- **Styling**: Custom medical-themed color palette

## Usage

1. Fill out the comprehensive medical form
2. Click "Assess Risk" to get your prediction
3. Review the risk level, confidence, and recommendations
4. Consult with healthcare providers as needed

## Contributing

This is an educational project. For improvements or suggestions, please consider the medical accuracy and safety implications.

## License

This project is for educational purposes only. Please ensure compliance with medical software regulations in your jurisdiction.
