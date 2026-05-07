from flask import Flask, jsonify, send_from_directory, Response
from flask_cors import CORS
import requests
import os

app = Flask(__name__)
application = app
handler = app
CORS(app)

CEIPAL_API_KEY  = 'f10390a9b03e7a58669692d8e0993899d15f57f5984d1de7e1'
CEIPAL_EMAIL    = 'it@inteliblue.com'
CEIPAL_PASSWORD = 'Inteliblue@2026'
CEIPAL_BASE     = 'https://api.ceipal.com/v2'

ceipal_token = None

def get_ceipal_token():
    global ceipal_token
    url = f"{CEIPAL_BASE}/createAuthtoken/"
    res = requests.post(url, json={
        'email': CEIPAL_EMAIL,
        'password': CEIPAL_PASSWORD,
        'apiKey': CEIPAL_API_KEY
    }, headers={'Content-Type': 'application/json'}, timeout=15)
    if res.status_code == 200 and res.text.strip():
        data = res.json()
        ceipal_token = data.get('access_token')
        return ceipal_token
    return None

def ceipal_get(endpoint, params=None):
    global ceipal_token
    if not ceipal_token:
        get_ceipal_token()
    url = f"{CEIPAL_BASE}/{endpoint}"
    headers = {'Authorization': f'Bearer {ceipal_token}', 'Content-Type': 'application/json'}
    res = requests.get(url, headers=headers, params=params, timeout=15)
    if res.status_code == 401:
        get_ceipal_token()
        headers['Authorization'] = f'Bearer {ceipal_token}'
        res = requests.get(url, headers=headers, params=params, timeout=15)
    if res.text.strip():
        return res.json()
    return {}

@app.route('/')
def index():
    with open(os.path.join(os.path.dirname(__file__), 'index.html'), 'r') as f:
        return Response(f.read(), mimetype='text/html')

@app.route('/api/debug')
def debug():
    try:
        token = get_ceipal_token()
        return jsonify({'token_ok': bool(token)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/candidates')
def get_candidates():
    try:
        data = ceipal_get('getApplicantsList/')
        candidates = data.get('data') or data.get('results') or (data if isinstance(data, list) else [])
        mapped = []
        for c in candidates:
            has_phone = bool(c.get('mobile_number') or c.get('other_phone'))
            has_email = bool(c.get('email'))
            has_location = bool(c.get('city') or c.get('state'))
            score = 70
            if has_phone: score += 10
            if has_email: score += 10
            if has_location: score += 5
            skills_raw = c.get('skills') or c.get('skill_set') or ''
            skills = [s.strip() for s in skills_raw.split(',')] if skills_raw else []
            mapped.append({
                'id': c.get('id') or c.get('applicant_id', ''),
                'name': f"{c.get('firstname','')} {c.get('lastname','')}".strip() or c.get('consultant_name', 'Unknown'),
                'email': c.get('email') or c.get('email_address_1', ''),
                'phone': c.get('mobile_number') or c.get('other_phone', ''),
                'location': f"{c.get('city','')} {c.get('state','')}".strip(),
                'status': c.get('applicant_status', ''),
                'source': c.get('source') or 'Ceipal',
                'skills': skills,
                'experience': str(c.get('total_experience', '')),
                'job_title': c.get('job_title') or c.get('applicant_status') or 'Candidate',
                'matched_at': c.get('created_at', ''),
                'score': min(score, 99),
                'job': {
                    'title': c.get('job_title') or 'Open Position',
                    'location': f"{c.get('city','')} {c.get('state','')}".strip(),
                    'type': c.get('employment_type') or 'Full-Time',
                    'auth': c.get('work_authorization') or 'All authorizations',
                    'experience': str(c.get('total_experience') or '3+') + ' years',
                    'skills': skills,
                    'description': 'Review full details in Ceipal.'
                }
            })
        return jsonify({'success': True, 'candidates': mapped, 'total': len(mapped)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/requisitions')
def get_requisitions():
    try:
        data = ceipal_get('getJobPostingsList/')
        jobs = data.get('data') or data.get('results') or []
        return jsonify({'success': True, 'requisitions': jobs})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
