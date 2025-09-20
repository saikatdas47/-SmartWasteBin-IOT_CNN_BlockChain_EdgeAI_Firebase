import numpy as np
from flask import Flask, request, jsonify, render_template
from PIL import Image
import logging
import requests
from io import BytesIO
import os

# === CONFIGURATION ===
MODEL_PATH = 'best_garbage_model.tflite'
CLASS_NAMES = ['biological', 'metal', 'paper', 'plastic']
IP_WEBCAM_URL = 'http://192.168.0.101:8080/shot.jpg'
SERVER_HOST = '0.0.0.0'
SERVER_PORT = 5001
STATIC_IMAGE_PATH = 'static/latest.jpg'

# === FLASK SETUP ===
app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# === SMART TFLITE INTERPRETER IMPORT ===
try:
    import tflite_runtime.interpreter as tflite
    interpreter = tflite.Interpreter(model_path=MODEL_PATH)
    logging.info("Using tflite_runtime (optimized for Raspberry Pi)")
except ImportError:
    from tensorflow.lite.python.interpreter import Interpreter
    interpreter = Interpreter(model_path=MODEL_PATH)
    logging.info("Using full TensorFlow interpreter (desktop fallback)")

interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# === IMAGE PREPROCESSING ===
def prepare_image(img, target_size=(299, 299)):
    img = img.resize(target_size, Image.Resampling.LANCZOS)
    img_array = np.asarray(img).astype(np.float32) / 255.0
    return np.expand_dims(img_array, axis=0)

# === ROUTES ===
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict_api():
    file = request.files.get('file')
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    try:
        img = Image.open(file.stream).convert('RGB')
        img_array = prepare_image(img)

        interpreter.set_tensor(input_details[0]['index'], img_array)
        interpreter.invoke()
        preds = interpreter.get_tensor(output_details[0]['index'])

        pred_class = np.argmax(preds[0])
        confidence = float(np.max(preds[0])) * 100

        return jsonify({
            'class': CLASS_NAMES[pred_class],
            'confidence': round(confidence, 2)
        })
    except Exception as e:
        return jsonify({'error': f'Prediction failed: {e}'}), 500

@app.route('/capture', methods=['GET'])
def capture_from_phone():
    try:
        response = requests.get(IP_WEBCAM_URL, timeout=3)
        if response.status_code != 200:
            return jsonify({'error': 'Image fetch failed'}), 500

        os.makedirs('static', exist_ok=True)
        with open(STATIC_IMAGE_PATH, 'wb') as f:
            f.write(response.content)

        img = Image.open(BytesIO(response.content)).convert('RGB')
        img_array = prepare_image(img)

        interpreter.set_tensor(input_details[0]['index'], img_array)
        interpreter.invoke()
        preds = interpreter.get_tensor(output_details[0]['index'])

        pred_class = np.argmax(preds[0])
        confidence = float(np.max(preds[0])) * 100

        return jsonify({
            'class': CLASS_NAMES[pred_class],
            'confidence': round(confidence, 2),
            'image_url': '/' + STATIC_IMAGE_PATH
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# === START SERVER ===
if __name__ == '__main__':
    print(f"ð€ Running on http://localhost:{SERVER_PORT}")
    app.run(host=SERVER_HOST, port=SERVER_PORT, threaded=False)