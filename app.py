from flask import Flask, render_template, request, jsonify
import os
import json
import uuid

app = Flask(__name__)

# --- CONFIGURATION ---
DATA_FILE = os.path.join('data', 'surgery_data.json')
os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)

DISEASE_INFO = {
    'Heart': 'Heart-related condition. Monitor BP and heart rate.',
    'Liver': 'Liver function needs monitoring.',
    'Kidney': 'Kidney function needs monitoring.',
    'Diabetes': 'Blood sugar levels should be controlled.',
    'Major Surgery': 'Monitor recovery and complications.',
    'Brain': 'Neurological check recommended.',
    'Bone': 'Orthopedic condition.',
    'IVF': 'Treatment follow-up required.'
}

TEST_ADVICE = {
    'blood_pressure': lambda x: "Hypertension risk." if x > 140 else "Normal.",
    'heart_rate': lambda x: "Tachycardia risk." if x > 100 else "Normal.",
    'pulse_rate': lambda x: "Pulse irregularity." if x > 100 else "Normal.",
    'sugar_level': lambda x: "High sugar level." if x > 140 else "Normal."
}

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            try:
                return json.load(f)
            except:
                return {}
    return {}

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/data', methods=['GET'])
def get_data():
    hospital_id = request.args.get('hospital_id')
    db = load_data()
    # Return ONLY the data for this specific hospital
    if hospital_id not in db:
        db[hospital_id] = {}
        save_data(db)
    return jsonify(db.get(hospital_id, {}))

@app.route('/api/add_department', methods=['POST'])
def add_department():
    data = request.json
    hospital_id = data.get('hospital_id')
    dept_name = data.get('dept_name', '').strip()
    icon = data.get('icon', '🏥')
    
    db = load_data()
    if hospital_id not in db:
        db[hospital_id] = {}

    if dept_name and dept_name not in db[hospital_id]:
        db[hospital_id][dept_name] = {
            "icon": icon,
            "patients": []
        }
        save_data(db)
        return jsonify({"success": True, "message": "Department added"})
    return jsonify({"success": False, "message": "Invalid or duplicate department"})

@app.route('/api/add_patient', methods=['POST'])
def add_patient():
    data = request.json
    hospital_id = data.get('hospital_id')
    dept_name = data.get('dept_name')
    patient_name = data.get('patient_name')
    
    if not patient_name or not dept_name or not hospital_id:
        return jsonify({"success": False, "message": "Missing details"})
        
    db = load_data()
    if hospital_id in db and dept_name in db[hospital_id]:
        new_patient = {
            'id': str(uuid.uuid4())[:6].upper(),
            'name': patient_name,
            'status': 'Pre-Op',
            'report_generated': False,
            'report_text': ""
        }
        db[hospital_id][dept_name]['patients'].append(new_patient)
        save_data(db)
        return jsonify({"success": True})
        
    return jsonify({"success": False, "message": "Department not found"})

@app.route('/generate_report', methods=['POST'])
def generate_report():
    data = request.json
    hospital_id = data.get('hospital_id')
    dept_name = data.get('dept_name')
    patient_id = data.get('patient_id')
    
    name = data.get('name', 'N/A')
    surgeon = data.get('surgeon', 'N/A')
    blood_type = data.get('blood_type', 'N/A')
    priority = data.get('priority', 'Routine')
    procedure_type = data.get('procedure_type', 'N/A')
    doctor_notes = data.get('doctor_notes', 'No notes provided.')
    surgery_date = data.get('surgery_date', 'TBD')
    followup_date = data.get('followup_date', 'TBD')
    
    bp = int(data.get('blood_pressure') or 0)
    hr = int(data.get('heart_rate') or 0)
    sugar = int(data.get('sugar_level') or 0)
    
    report = f"--- COMPREHENSIVE SURGICAL REPORT ---\n\n"
    report += f"PATIENT: {name} (ID: {patient_id})\n"
    report += f"SURGEON: {surgeon}\n"
    report += f"BLOOD TYPE: {blood_type}\n"
    report += f"PRIORITY: {priority}\n"
    report += f"PROCEDURE TYPE: {procedure_type}\n\n"
    
    report += f"SCHEDULE:\n"
    report += f"- Surgery Date: {surgery_date}\n"
    report += f"- Follow-up Date: {followup_date}\n\n"
    
    report += "DISEASES / CONDITIONS:\n"
    diseases = data.get('diseases', [])
    if diseases:
        for d in diseases:
            report += f"- {d}: {DISEASE_INFO.get(d, '')}\n"
    else:
        report += "- No conditions selected.\n"
    
    report += f"\nVITALS ANALYSIS:\n"
    report += f"- BP: {bp} ({TEST_ADVICE['blood_pressure'](bp)})\n"
    report += f"- HR: {hr} ({TEST_ADVICE['heart_rate'](hr)})\n"
    report += f"- Sugar: {sugar} ({TEST_ADVICE['sugar_level'](sugar)})\n"
    
    report += f"\nDOCTOR'S PROCEDURE NOTES:\n"
    report += f"{doctor_notes}\n"
    report += "\n------------------------------------"
    
    db = load_data()
    if hospital_id in db and dept_name in db[hospital_id]:
        for p in db[hospital_id][dept_name]['patients']:
            if p['id'] == patient_id:
                p['status'] = 'Verified'
                p['report_generated'] = True
                p['report_text'] = report
                save_data(db)
                break
                
    return jsonify({'success': True, 'report': report})

if __name__ == '__main__':
    app.run(debug=True, port=5000)