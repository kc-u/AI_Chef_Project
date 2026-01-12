from flask import Flask, request, jsonify
import os
import tempfile
from inference import predict_image

app = Flask(__name__)

@app.route('/predict', methods=['POST'])
def predict():
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No image selected'}), 400

    # Save to temp file for inference
    with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tf:
        file.save(tf.name)
        temp_path = tf.name

    try:
        # Run inference
        detected_ingredients = predict_image(temp_path)
        return jsonify({'detected_ingredients': detected_ingredients})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

if __name__ == '__main__':
    # Local dev
    app.run(host='0.0.0.0', port=5001)
