import os
import json
import urllib.request
import pickle
import numpy as np
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from database import db, User, SensorReading, Questionnaire, ScreeningLog
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

app = Flask(__name__)
CORS(app)

# Database Configuration
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'pancreatic_risk_secret_key_135'

db.init_app(app)

# Global variables for model and scaler
model = None
scaler = None

def load_ai_model():
    global model, scaler
    model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'model.pkl')
    scaler_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'scaler.pkl')
    
    if os.path.exists(model_path) and os.path.exists(scaler_path):
        try:
            with open(model_path, 'rb') as f:
                model = pickle.load(f)
            with open(scaler_path, 'rb') as f:
                scaler = pickle.load(f)
            print("AI Model and Scaler loaded successfully.")
        except Exception as e:
            print(f"Error loading AI model: {e}. Fallback to rule-based evaluation will be used.")
    else:
        print("AI model pickle files not found. Using fallback rule-based risk prediction.")

# Gemini API Configuration
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

def evaluate_risk_with_gemini(age, bmi, smoking, alcohol, diabetes, family_history, weight_loss, pain, appetite, jaundice, mq135, mq3, mq7, ph, ec):
    if not GEMINI_API_KEY:
        print("Gemini API key not configured.")
        return None
        
    prompt = f"""
    You are an expert AI pancreatic cancer risk assessment screening system.
    Evaluate the patient's risk based on their demographics, clinical symptoms, and breath/saliva IoT sensor readings.
    
    PATIENT PROFILE:
    - Age: {age}
    - BMI: {bmi}
    - Smoking History: {"Yes" if smoking else "No"}
    - Alcohol Consumption: {"Yes" if alcohol else "No"}
    - Type-2 Diabetes History: {"Yes" if diabetes else "No"}
    - Family Pancreatic Cancer History: {"Yes" if family_history else "No"}
    - Unexplained Weight Loss: {"Yes" if weight_loss else "No"}
    - Abdominal/Back Pain: {"Yes" if pain else "No"}
    - Appetite Changes: {"Yes" if appetite else "No"}
    - Jaundice Signs (Yellow Eyes/Skin): {"Yes" if jaundice else "No"}
    
    PHYSIOLOGICAL BIOMARKERS (IoT Sensors):
    - Breath MQ135 (VOCs / Amines): {mq135} PPM
    - Breath MQ3 (Alcohol / VOCs): {mq3} PPM
    - Breath MQ7 (Carbon Monoxide): {mq7} PPM
    - Saliva pH Level: {ph} pH (Normal range: 6.5 to 7.4. Significant deviance is an indicator)
    - Saliva Conductivity (EC): {ec} mS/cm (Normal range: 1.5 to 4.5 mS/cm)
    
    EVALUATION INSTRUCTIONS:
    1. Determine overall risk level: 'Low', 'Moderate', or 'High'.
    2. Estimate prediction confidence percentage (0 to 100).
    3. Generate custom diagnostic screening recommendations. Keep the text concise (1-3 sentences), structured, and clinically sound.
    4. Estimate the AI portion of the risk score (ai_score, between 0.0 and 100.0) based on clinical severity. Higher values mean higher risk.
    
    You MUST output ONLY a raw JSON object (no explanations, no formatting markdown like ```json, just the pure JSON) with this exact schema:
    {{
        "risk_level": "Low" | "Moderate" | "High",
        "ai_confidence": float,
        "ai_score": float,
        "recommendations": "string"
    }}
    """
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }]
    }
    
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            text_response = res_data['candidates'][0]['content']['parts'][0]['text']
            
            cleaned_text = text_response.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text[7:]
            elif cleaned_text.startswith("```"):
                cleaned_text = cleaned_text[3:]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()
            
            parsed = json.loads(cleaned_text)
            if all(k in parsed for k in ("risk_level", "ai_confidence", "ai_score", "recommendations")):
                return parsed
            else:
                print("Gemini response missing keys:", parsed)
                return None
    except Exception as e:
        print(f"Gemini API invocation failed: {e}")
        return None

# Initial Database Setup
with app.app_context():
    db.create_all()
    # Create a demo user if it doesn't exist
    if not User.query.filter_by(username='demo').first():
        demo_user = User(username='demo', email='demo@screening.io')
        demo_user.set_password('password123')
        db.session.add(demo_user)
        db.session.commit()
        print("Demo user created (User: demo, Pass: password123)")

# UI Dashboard Route
@app.route('/')
def home():
    return render_template('index.html')

# API: Auth Routes
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or 'username' not in data or 'password' not in data or 'email' not in data:
        return jsonify({'message': 'Missing fields'}), 400
        
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'message': 'Username already exists'}), 400
        
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'Email already registered'}), 400
        
    user = User(username=data['username'], email=data['email'])
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    
    return jsonify({'message': 'Registration successful', 'user_id': user.id}), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'message': 'Missing fields'}), 400
        
    user = User.query.filter_by(username=data['username']).first()
    if not user or not user.check_password(data['password']):
        return jsonify({'message': 'Invalid credentials'}), 401
        
    return jsonify({
        'message': 'Login successful',
        'user_id': user.id,
        'username': user.username,
        'email': user.email
    }), 200

# API: Telemetry Route (ESP32 Post / Web Simulator Post)
@app.route('/api/telemetry', methods=['POST'])
def save_telemetry():
    data = request.get_json()
    if not data or 'user_id' not in data:
        return jsonify({'message': 'User ID required'}), 400
        
    reading = SensorReading(
        user_id=data['user_id'],
        mq135_ppm=float(data.get('mq135_ppm', 0)),
        mq3_ppm=float(data.get('mq3_ppm', 0)),
        mq7_ppm=float(data.get('mq7_ppm', 0)),
        saliva_ph=float(data.get('saliva_ph', 7.0)),
        saliva_ec=float(data.get('saliva_ec', 3.0))
    )
    db.session.add(reading)
    db.session.commit()
    
    return jsonify({'message': 'Sensor reading saved successfully'}), 201

@app.route('/api/telemetry/latest/<int:user_id>', methods=['GET'])
def get_latest_telemetry(user_id):
    reading = SensorReading.query.filter_by(user_id=user_id).order_by(SensorReading.timestamp.desc()).first()
    if not reading:
        # Return default values if no readings are in the database yet
        return jsonify({
            'mq135_ppm': 35.0,
            'mq3_ppm': 12.0,
            'mq7_ppm': 5.0,
            'saliva_ph': 7.0,
            'saliva_ec': 2.8,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    return jsonify({
        'mq135_ppm': reading.mq135_ppm,
        'mq3_ppm': reading.mq3_ppm,
        'mq7_ppm': reading.mq7_ppm,
        'saliva_ph': reading.saliva_ph,
        'saliva_ec': reading.saliva_ec,
        'timestamp': reading.timestamp.isoformat()
    }), 200

# Helper: PCRI Index Calculation
def calculate_pcri(voc_score, ph_score, ec_score, ai_score):
    pcri = (0.30 * voc_score) + (0.20 * ph_score) + (0.20 * ec_score) + (0.30 * ai_score)
    return round(max(0.0, min(100.0, pcri)), 1)

# API: Evaluate screening risk
@app.route('/api/predict', methods=['POST'])
def predict_risk():
    global model, scaler
    data = request.get_json()
    if not data or 'user_id' not in data:
        return jsonify({'message': 'User ID required'}), 400
        
    user_id = data['user_id']
    
    # 1. Fetch clinical survey values
    age = int(data.get('age', 40))
    bmi = float(data.get('bmi', 24.5))
    smoking = int(data.get('smoking_history', 0))
    alcohol = int(data.get('alcohol_consumption', 0))
    diabetes = int(data.get('diabetes', 0))
    family_history = int(data.get('family_history', 0))
    weight_loss = int(data.get('weight_loss', 0))
    pain = int(data.get('abdominal_pain', 0))
    appetite = int(data.get('appetite_changes', 0))
    jaundice = int(data.get('jaundice', 0))
    
    # Save the survey values
    survey = Questionnaire(
        user_id=user_id, age=age, bmi=bmi, smoking_history=smoking,
        alcohol_consumption=alcohol, diabetes=diabetes, family_history=family_history,
        weight_loss=weight_loss, abdominal_pain=pain, appetite_changes=appetite, jaundice=jaundice
    )
    db.session.add(survey)
    
    # 2. Get latest sensor reading (or fall back to passed telemetry parameters)
    latest_sensor = SensorReading.query.filter_by(user_id=user_id).order_by(SensorReading.timestamp.desc()).first()
    
    mq135 = float(data.get('mq135_ppm', latest_sensor.mq135_ppm if latest_sensor else 35.0))
    mq3 = float(data.get('mq3_ppm', latest_sensor.mq3_ppm if latest_sensor else 12.0))
    mq7 = float(data.get('mq7_ppm', latest_sensor.mq7_ppm if latest_sensor else 5.0))
    ph = float(data.get('saliva_ph', latest_sensor.saliva_ph if latest_sensor else 7.0))
    ec = float(data.get('saliva_ec', latest_sensor.saliva_ec if latest_sensor else 2.8))
    
    # 3. Calculate individual PCRI Components first
    # Breath score: normal combined PPM is low. Normal VOC sum < 50. Normalize total PPM (0 to 490 max scale)
    voc_sum = mq135 + mq3 + mq7
    voc_score = min(100.0, (voc_sum / 350.0) * 100.0)
    
    # pH score: Saliva normal is 6.5 to 7.4. Max deviation is mapped to 1.5 pH units.
    ph_dev = abs(ph - 7.0)
    ph_score = min(100.0, (ph_dev / 1.5) * 100.0)
    
    # EC score: Saliva conductivity normal 1.5 - 4.5.
    ec_score = max(0.0, min(100.0, ((ec - 1.5) / 6.0) * 100.0))

    # Try Gemini API Evaluation First
    gemini_res = evaluate_risk_with_gemini(
        age, bmi, smoking, alcohol, diabetes, family_history, weight_loss, pain, appetite, jaundice,
        mq135, mq3, mq7, ph, ec
    )
    
    if gemini_res:
        print("Using Gemini API for risk screening analysis.")
        ai_confidence = gemini_res['ai_confidence']
        ai_score = gemini_res['ai_score']
        risk_level = gemini_res['risk_level']
        rec = gemini_res['recommendations']
        
        # Calculate final combined PCRI score using Gemini's AI score
        pcri_score = calculate_pcri(voc_score, ph_score, ec_score, ai_score)
        
        # Align PCRI score boundary with Gemini's classified risk level to maintain UI gauge consistency
        if risk_level == 'Low' and pcri_score > 40.0:
            pcri_score = 40.0
        elif risk_level == 'Moderate' and (pcri_score <= 40.0 or pcri_score > 70.0):
            pcri_score = 55.0
        elif risk_level == 'High' and pcri_score <= 70.0:
            pcri_score = 85.0
    else:
        print("Falling back to local ML model / rules prediction engine.")
        # 3. Predict via Machine Learning Model fallback
        ai_confidence = 50.0 # Default
        predicted_risk_class = 0 # 0: Low, 1: Mod, 2: High
        
        # Try reloading model if currently none
        if model is None:
            load_ai_model()
            
        if model is not None and scaler is not None:
            try:
                features = np.array([[
                    age, bmi, smoking, alcohol, diabetes, family_history,
                    weight_loss, pain, appetite, jaundice,
                    mq135, mq3, mq7, ph, ec
                ]])
                scaled_features = scaler.transform(features)
                predicted_risk_class = int(model.predict(scaled_features)[0])
                prob = model.predict_proba(scaled_features)[0]
                
                # Confidence represents model's probability distribution for its prediction
                ai_confidence = round(float(prob[predicted_risk_class]) * 100, 2)
                ai_score = (prob[2] + 0.5 * prob[1]) * 100.0
            except Exception as e:
                print(f"Prediction engine error: {e}. Fallback rule-based prediction used.")
                # Rule based AI Score fallback
                ai_score = 15.0
                if age > 60: ai_score += 15.0
                if diabetes: ai_score += 15.0
                if jaundice: ai_score += 35.0
                if family_history: ai_score += 20.0
                ai_score = min(ai_score, 100.0)
                predicted_risk_class = 0 if ai_score < 40 else (1 if ai_score < 70 else 2)
        else:
            # Rule based AI Score fallback
            ai_score = 15.0
            if age > 60: ai_score += 15.0
            if diabetes: ai_score += 15.0
            if jaundice: ai_score += 35.0
            if family_history: ai_score += 20.0
            ai_score = min(ai_score, 100.0)
            predicted_risk_class = 0 if ai_score < 40 else (1 if ai_score < 70 else 2)
            ai_confidence = 100.0
            
        # Final combined score
        pcri_score = calculate_pcri(voc_score, ph_score, ec_score, ai_score)
        
        # Categorize Risk
        if pcri_score <= 40.0:
            risk_level = 'Low'
            rec = "Screening indicates low risk. Maintain healthy diet (high fiber, low saturated fats), regular exercise, and avoid smoking. Repeat screening in 6 months for preventive tracking."
        elif pcri_score <= 70.0:
            risk_level = 'Moderate'
            rec = "Screening suggests moderate risk profile. Recommend consultation with a healthcare provider to review metabolic panels, dietary adjustments, and active blood sugar tracking. Repeat screening in 3 months."
        else:
            risk_level = 'High'
            rec = "Screening reveals high risk indicators. Immediate clinical consultation is strongly recommended. Suggest discussing blood markers (CA19-9), abdominal ultrasound or MRI scans, and pancreatic enzyme assessments with a specialist."
        
    # Save the Screening Log
    log = ScreeningLog(
        user_id=user_id,
        pcri_score=pcri_score,
        risk_level=risk_level,
        ai_confidence=ai_confidence,
        recommendations=rec
    )
    db.session.add(log)
    db.session.commit()
    
    return jsonify({
        'pcri_score': pcri_score,
        'risk_level': risk_level,
        'ai_confidence': ai_confidence,
        'recommendations': rec,
        'components': {
            'breath_voc_score': round(voc_score, 1),
            'saliva_ph_score': round(ph_score, 1),
            'saliva_ec_score': round(ec_score, 1),
            'ai_prediction_score': round(ai_score, 1)
        },
        'timestamp': log.timestamp.isoformat()
    }), 200

# API: Historical trend
@app.route('/api/history/<int:user_id>', methods=['GET'])
def get_history(user_id):
    logs = ScreeningLog.query.filter_by(user_id=user_id).order_by(ScreeningLog.timestamp.desc()).all()
    history = []
    for l in logs:
        history.append({
            'id': l.id,
            'pcri_score': l.pcri_score,
            'risk_level': l.risk_level,
            'ai_confidence': l.ai_confidence,
            'recommendations': l.recommendations,
            'timestamp': l.timestamp.isoformat()
        })
    return jsonify(history), 200

# API: Generate and download screening report PDF
@app.route('/api/generate-pdf/<int:log_id>', methods=['GET'])
def generate_pdf(log_id):
    log = ScreeningLog.query.get_or_404(log_id)
    user = User.query.get(log.user_id)
    
    # Find matching questionnaire and sensor reading within close timestamp
    survey = Questionnaire.query.filter_by(user_id=log.user_id).order_by(Questionnaire.timestamp.desc()).first()
    sensors = SensorReading.query.filter_by(user_id=log.user_id).order_by(SensorReading.timestamp.desc()).first()
    
    pdf_filename = f"PCRI_Report_Log_{log.id}.pdf"
    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), pdf_filename)
    
    doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    story = []
    
    # Styling
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        textColor=colors.HexColor('#1E3A8A'),
        spaceAfter=12
    )
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.gray,
        spaceAfter=20
    )
    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=13,
        textColor=colors.HexColor('#2563EB'),
        spaceBefore=12,
        spaceAfter=8,
        borderPadding=2
    )
    body_style = styles['Normal']
    alert_style = ParagraphStyle(
        'Alert',
        parent=styles['Normal'],
        fontSize=11,
        fontName='Helvetica-Bold',
        textColor=colors.white
    )
    
    # Document Header
    story.append(Paragraph("PANCREATIC CANCER RISK ASSESSMENT REPORT", title_style))
    story.append(Paragraph(f"AI-driven Multi-Sensor Non-Invasive Screening Device • Generated on: {log.timestamp.strftime('%Y-%m-%d %H:%M:%S')}", subtitle_style))
    story.append(Spacer(1, 10))
    
    # Patient Info Table
    info_data = [
        [Paragraph("<b>Patient Username:</b>", body_style), Paragraph(user.username, body_style),
         Paragraph("<b>Email:</b>", body_style), Paragraph(user.email, body_style)],
        [Paragraph("<b>Age:</b>", body_style), Paragraph(str(survey.age) if survey else "N/A", body_style),
         Paragraph("<b>BMI:</b>", body_style), Paragraph(str(survey.bmi) if survey else "N/A", body_style)]
    ]
    info_table = Table(info_data, colWidths=[120, 130, 100, 150])
    info_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB'))
    ]))
    story.append(info_table)
    story.append(Spacer(1, 15))
    
    # Screening Summary (Colored risk box)
    risk_color = '#EF4444' if log.risk_level == 'High' else ('#F59E0B' if log.risk_level == 'Moderate' else '#10B981')
    risk_summary_data = [
        [Paragraph(f"PCRI SCORE: {log.pcri_score} / 100", alert_style), 
         Paragraph(f"RISK LEVEL: {log.risk_level.upper()}", alert_style),
         Paragraph(f"AI CONFIDENCE: {log.ai_confidence}%", alert_style)]
    ]
    risk_table = Table(risk_summary_data, colWidths=[160, 170, 170])
    risk_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(risk_color)),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('PADDING', (0, 0), (-1, -1), 12),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
    ]))
    story.append(risk_table)
    story.append(Spacer(1, 15))
    
    # Biomarker Reading
    story.append(Paragraph("Biomarker and Sensor Readings", section_style))
    sensor_data = [
        [Paragraph("<b>Biomarker Sensor Channel</b>", body_style), Paragraph("<b>Measured Value</b>", body_style), Paragraph("<b>Standard Reference Range</b>", body_style)],
        [Paragraph("MQ135 (Breath VOC / Amines)", body_style), Paragraph(f"{sensors.mq135_ppm if sensors else 35.0} PPM", body_style), Paragraph("< 80 PPM (Low Background)", body_style)],
        [Paragraph("MQ3 (Breath Alcohol / Organics)", body_style), Paragraph(f"{sensors.mq3_ppm if sensors else 12.0} PPM", body_style), Paragraph("< 35 PPM (Low Background)", body_style)],
        [Paragraph("MQ7 (Breath Carbon Monoxide)", body_style), Paragraph(f"{sensors.mq7_ppm if sensors else 5.0} PPM", body_style), Paragraph("< 20 PPM (Low Background)", body_style)],
        [Paragraph("Salivary pH (Acidic Dev)", body_style), Paragraph(f"{sensors.saliva_ph if sensors else 7.0} pH", body_style), Paragraph("6.5 - 7.5 pH (Normal Saliva)", body_style)],
        [Paragraph("Salivary Electrical Conductivity", body_style), Paragraph(f"{sensors.saliva_ec if sensors else 2.8} mS/cm", body_style), Paragraph("1.5 - 4.5 mS/cm (Normal range)", body_style)]
    ]
    sensor_table = Table(sensor_data, colWidths=[200, 150, 150])
    sensor_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E5E7EB')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')])
    ]))
    story.append(sensor_table)
    story.append(Spacer(1, 15))
    
    # Clinical Symptoms Checklist
    story.append(Paragraph("Clinical Risk Checklist", section_style))
    def yes_no(val):
        return "Yes" if val == 1 else "No"
    
    symp_data = [
        [Paragraph("<b>Risk Metric</b>", body_style), Paragraph("<b>Status</b>", body_style),
         Paragraph("<b>Risk Metric</b>", body_style), Paragraph("<b>Status</b>", body_style)],
        [Paragraph("Smoking History", body_style), Paragraph(yes_no(survey.smoking_history) if survey else "No", body_style),
         Paragraph("Diabetes History", body_style), Paragraph(yes_no(survey.diabetes) if survey else "No", body_style)],
        [Paragraph("Family Cancer History", body_style), Paragraph(yes_no(survey.family_history) if survey else "No", body_style),
         Paragraph("Unexplained Weight Loss", body_style), Paragraph(yes_no(survey.weight_loss) if survey else "No", body_style)],
        [Paragraph("Abdominal Pain (Back-radiating)", body_style), Paragraph(yes_no(survey.abdominal_pain) if survey else "No", body_style),
         Paragraph("Jaundice (Skin/Eye Yellowing)", body_style), Paragraph(yes_no(survey.jaundice) if survey else "No", body_style)]
    ]
    symp_table = Table(symp_data, colWidths=[160, 90, 160, 90])
    symp_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E5E7EB'))
    ]))
    story.append(symp_table)
    story.append(Spacer(1, 15))
    
    # Recommendations
    story.append(Paragraph("Clinical Recommendations", section_style))
    story.append(Paragraph(log.recommendations, body_style))
    story.append(Spacer(1, 20))
    
    # Disclaimer
    story.append(Paragraph("<b>Disclaimer:</b> This system is designed as an AI-driven, multi-sensor early non-invasive screening aid for estimating risk metrics. It does not replace a clinical diagnosis. Pancreatic cancer screenings must be confirmed using standard hospital pathology tests (MRI, CT Scan, biopsy, and serum CA19-9 tests) under a physician's guidance.", ParagraphStyle('Disc', parent=body_style, fontSize=8, textColor=colors.HexColor('#4B5563'))))
    
    # Build Document
    doc.build(story)
    
    return send_file(pdf_path, as_attachment=True)

if __name__ == '__main__':
    # Initial load of AI model
    load_ai_model()
    app.run(host='0.0.0.0', port=5000, debug=True)
