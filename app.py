from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import joblib
import numpy as np
import os
import json
import time
from datetime import datetime
import threading
import requests
from thingspeak_config import *

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global variables for sensor data
sensor_data = {
    'heart_rate': 0,
    'spo2': 0,
    'temperature': 0,
    'last_update': None,
    'connected': False
}

# Load the trained model and scaler
try:
    model = joblib.load('models/pre_eclampsia_model.pkl')
    scaler = joblib.load('models/scaler.pkl')
    feature_columns = joblib.load('models/feature_columns.pkl')
    print("Model loaded successfully!")
except Exception as e:
    print(f"Error loading model: {e}")
    model = None
    scaler = None
    feature_columns = None

@app.route('/')
def index():
    """Render the main page with the prediction form"""
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    """Handle prediction requests"""
    try:
        if model is None:
            return jsonify({'error': 'Model not loaded'}), 500
        
        # Get form data
        data = request.get_json()
        
        # Extract features in the correct order
        features = []
        for col in feature_columns:
            value = data.get(col, 0)
            try:
                features.append(float(value))
            except (ValueError, TypeError):
                features.append(0.0)
        
        # Convert to numpy array and reshape
        features_array = np.array(features).reshape(1, -1)
        
        # Scale the features
        features_scaled = scaler.transform(features_array)
        
        # Make prediction
        prediction = model.predict(features_scaled)[0]
        probability = model.predict_proba(features_scaled)[0]
        
        # Get risk level
        risk_level = "High Risk" if prediction == 1 else "Low Risk"
        confidence = max(probability) * 100
        
        # Get feature importance for explanation
        feature_importance = dict(zip(feature_columns, model.feature_importances_))
        top_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return jsonify({
            'prediction': int(prediction),
            'risk_level': risk_level,
            'confidence': round(confidence, 2),
            'top_features': top_features,
            'recommendations': get_recommendations(prediction, data)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_recommendations(prediction, data):
    """Generate medical recommendations based on prediction and input data"""
    recommendations = []
    
    if prediction == 1:
        recommendations.extend([
            "Seek immediate medical attention",
            "Monitor blood pressure regularly",
            "Reduce sodium intake",
            "Get adequate rest and avoid stress",
            "Consider hospitalization for close monitoring"
        ])
    else:
        recommendations.extend([
            "Continue regular prenatal care",
            "Monitor blood pressure weekly",
            "Maintain healthy diet",
            "Stay hydrated",
            "Report any new symptoms immediately"
        ])
    
    # Add specific recommendations based on input values
    if data.get('systolic_bp', 0) > 140 or data.get('diastolic_bp', 0) > 90:
        recommendations.append("Blood pressure is elevated - consult your doctor")
    
    if data.get('protein_urine', 0) > 0.3:
        recommendations.append("Protein in urine detected - requires medical evaluation")
    
    if data.get('headache_severity', 0) >= 2:
        recommendations.append("Severe headaches - seek immediate medical attention")
    
    return recommendations

@app.route('/about')
def about():
    """Render the about page"""
    return render_template('about.html')

@app.route('/dashboard')
def dashboard():
    """Render the real-time sensor dashboard"""
    return render_template('dashboard.html')

@app.route('/api/sensor-data', methods=['GET', 'POST'])
def sensor_data_api():
    """API endpoint for ESP32 to send sensor data (legacy)"""
    global sensor_data
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            
            # Update sensor data
            sensor_data.update({
                'heart_rate': data.get('heart_rate', sensor_data['heart_rate']),
                'spo2': data.get('spo2', sensor_data['spo2']),
                'temperature': data.get('temperature', sensor_data['temperature']),
                'last_update': datetime.now().isoformat(),
                'connected': True
            })
            
            # Emit to connected clients via WebSocket
            socketio.emit('sensor_update', sensor_data)
            
            return jsonify({'status': 'success', 'message': 'Data received'})
            
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 400
    
    elif request.method == 'GET':
        return jsonify(sensor_data)

@app.route('/api/thingspeak-data', methods=['GET'])
def thingspeak_data_api():
    """API endpoint to get current ThingSpeak data"""
    global sensor_data
    
    # Fetch latest data from ThingSpeak
    fetch_thingspeak_data()
    return jsonify(sensor_data)

@app.route('/api/thingspeak-history', methods=['GET'])
def thingspeak_history_api():
    """API endpoint to get historical ThingSpeak data"""
    history = fetch_thingspeak_history()
    return jsonify({'history': history})

@app.route('/api/debug-thingspeak', methods=['GET'])
def debug_thingspeak_api():
    """Debug endpoint to test ThingSpeak connection"""
    try:
        url = f"{THINGSPEAK_FEEDS_URL}/last.json"
        params = {
            'api_key': THINGSPEAK_READ_API_KEY,
            'results': 1
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        return jsonify({
            'status_code': response.status_code,
            'url': url,
            'response': response.json() if response.status_code == 200 else response.text,
            'config': {
                'channel_id': THINGSPEAK_CHANNEL_ID,
                'api_key': THINGSPEAK_READ_API_KEY[:10] + '...'  # Hide full API key
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)})

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('sensor_update', sensor_data)

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')

def fetch_thingspeak_data():
    """Fetch latest data from ThingSpeak"""
    global sensor_data
    
    try:
        # Construct ThingSpeak API URL
        url = f"{THINGSPEAK_FEEDS_URL}/last.json"
        params = {
            'api_key': THINGSPEAK_READ_API_KEY,
            'results': 1
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # Check if data has feeds array or is direct feed data
            if 'feeds' in data and len(data['feeds']) > 0:
                feed = data['feeds'][0]
            elif 'field1' in data or 'field2' in data or 'field3' in data:
                # Direct feed data (no feeds array)
                feed = data
            else:
                print("No valid feed data found in ThingSpeak response")
                print(f"Response data: {data}")
                return False
                
            # Extract sensor data based on field mappings
            heart_rate = float(feed.get(f'field{FIELD_MAPPINGS["heart_rate"]}', 0))
            spo2 = float(feed.get(f'field{FIELD_MAPPINGS["spo2"]}', 0))
            temperature = float(feed.get(f'field{FIELD_MAPPINGS["temperature"]}', 0))
            
            # Debug: Print raw data
            print(f"Raw ThingSpeak data: HR={heart_rate}, SpO2={spo2}, Temp={temperature}")
            print(f"Feed data: {feed}")
            
            # Update sensor data - accept all values, even 0s
            sensor_data.update({
                'heart_rate': heart_rate,
                'spo2': spo2,
                'temperature': temperature,
                'last_update': feed.get('created_at', datetime.now().isoformat()),
                'connected': True
            })
            
            print(f"ThingSpeak data updated: HR={heart_rate}, SpO2={spo2}, Temp={temperature}")
            return True
        else:
            print(f"ThingSpeak API error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error fetching ThingSpeak data: {e}")
        return False

def fetch_thingspeak_history():
    """Fetch historical data from ThingSpeak for charts"""
    try:
        url = f"{THINGSPEAK_FEEDS_URL}.json"
        params = {
            'api_key': THINGSPEAK_READ_API_KEY,
            'results': RECENT_DATA_POINTS
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if 'feeds' in data:
                history = []
                for feed in data['feeds']:
                    # Accept all feeds, even with 0 values
                    history.append({
                        'timestamp': feed.get('created_at', ''),
                        'heart_rate': float(feed.get(f'field{FIELD_MAPPINGS["heart_rate"]}', 0)),
                        'spo2': float(feed.get(f'field{FIELD_MAPPINGS["spo2"]}', 0)),
                        'temperature': float(feed.get(f'field{FIELD_MAPPINGS["temperature"]}', 0))
                    })
                
                print(f"Fetched {len(history)} historical data points")
                return history
        else:
            print(f"ThingSpeak history API error: {response.status_code}")
        return []
        
    except Exception as e:
        print(f"Error fetching ThingSpeak history: {e}")
        return []

def thingspeak_data_loop():
    """Continuously fetch data from ThingSpeak"""
    global sensor_data
    
    while True:
        try:
            success = fetch_thingspeak_data()
            
            if success:
                # Emit to connected clients
                socketio.emit('sensor_update', sensor_data)
            else:
                # Mark as disconnected if fetch fails
                sensor_data['connected'] = False
                socketio.emit('sensor_update', sensor_data)
                
        except Exception as e:
            print(f"Error in ThingSpeak data loop: {e}")
            
        time.sleep(DATA_REFRESH_INTERVAL)

if __name__ == '__main__':
    # Start ThingSpeak data fetching thread
    thingspeak_thread = threading.Thread(target=thingspeak_data_loop, daemon=True)
    thingspeak_thread.start()
    
    # Run with SocketIO
    socketio.run(app, debug=True, host='0.0.0.0', port=4004)
