from flask import Flask, request, jsonify
from sentence_transformers import SentenceTransformer
import os

MODEL_NAME = os.environ.get('MODEL_NAME', 'all-MiniLM-L6-v2')
model = SentenceTransformer(MODEL_NAME)

app = Flask(__name__)

@app.route('/embed', methods=['POST'])
def embed():
    data = request.json
    text = data.get('text') or data.get('texts') or ''
    if isinstance(text, list):
        vecs = model.encode(text).tolist()
        return jsonify({'vectors': vecs})
    else:
        vec = model.encode(text).tolist()
        return jsonify({'vector': vec})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
