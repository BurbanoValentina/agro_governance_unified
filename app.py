from flask import Flask, request, jsonify
import google.generativeai as genai
import os

app = Flask(__name__)

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")

@app.route("/chat", methods=["POST"])
def chat():

    data = request.json
    message = data.get("message", "")

    prompt = f"""
    Eres Agro Governance Copilot.

    Proyecto:
    - Plataforma de gobernanza de IA para agricultura.
    - Detecta sesgos mediante Fairlearn.
    - Explica decisiones usando SHAP.
    - Realiza auditorías de cumplimiento.
    - Analiza riesgos de modelos de IA.

    Pregunta:
    {message}
    """

    response = model.generate_content(prompt)

    return jsonify({
        "response": response.text
    })

if __name__ == "__main__":
    app.run(debug=True)