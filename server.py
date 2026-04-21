try:
    # try to import flask, or return error if has not been installed
    from flask import Flask
    from flask import jsonify
    from flask import send_from_directory
except ImportError:
    print("You don't have Flask installed, run `$ pip3 install flask` and try again")
    exit(1)

import os, subprocess
from urllib import request
import json

static_file_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), './')
app = Flask(__name__)
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0 #disable cache

def _to_float(value):
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.replace('Bs', '').replace(' ', '').strip()
        if ',' in cleaned and '.' in cleaned:
            cleaned = cleaned.replace('.', '').replace(',', '.')
        else:
            cleaned = cleaned.replace(',', '.')
        return float(cleaned)
    raise ValueError('Formato de precio invalido')

def _extract_price(payload):
    price_keys = ['promedio', 'promedioReal', 'venta', 'precio', 'value', 'rate', 'monto']

    if isinstance(payload, dict):
        for key in price_keys:
            if key in payload and payload[key] not in (None, ''):
                return _to_float(payload[key]), payload

    if isinstance(payload, list):
        preferred = None
        for item in payload:
            if not isinstance(item, dict):
                continue
            name = str(item.get('nombre', '')).lower()
            if 'oficial' in name or 'bcv' in name or 'banco central' in name:
                preferred = item
                break
            if preferred is None:
                preferred = item
        if preferred is not None:
            for key in price_keys:
                if key in preferred and preferred[key] not in (None, ''):
                    return _to_float(preferred[key]), preferred

    raise ValueError('No se encontro una tasa valida en la respuesta')

def _normalize_ves_price(price_number):
    # Ajuste defensivo: algunos proveedores pueden devolver la tasa con un corrimiento decimal.
    # Si llega en un rango anormalmente alto para USD/VES, corrige una posicion decimal.
    if 200 <= price_number < 2000:
        return price_number / 10
    return price_number

def _fetch_dolarapi_payload():
    endpoints = [
        'https://ve.dolarapi.com/v1/dolares/oficial',
        'https://ve.dolarapi.com/v1/dolares'
    ]

    last_error = None
    for endpoint in endpoints:
        try:
            with request.urlopen(endpoint, timeout=10) as response:
                body = response.read().decode('utf-8', errors='ignore')
            return json.loads(body)
        except Exception as error:
            last_error = error

    raise RuntimeError(f'No se pudo consultar ve.dolarapi.com: {last_error}')

@app.route('/api/dolar-ve', methods=['GET'])
@app.route('/api/dolar-bcv', methods=['GET'])
def ve_dollar_price():
    try:
        payload = _fetch_dolarapi_payload()
        price_number, source_item = _extract_price(payload)
        price_number = _normalize_ves_price(price_number)
        source_date = source_item.get('fechaActualizacion') or source_item.get('fecha') or 'actualizado desde ve.dolarapi.com'
        return jsonify({
            'price': f"{price_number:.2f}",
            'source': 've.dolarapi.com',
            'sourceDate': source_date
        })
    except Exception as error:
        return jsonify({'error': f'No se pudo consultar DolarAPI VE: {error}'}), 502

# Serving the index file
@app.route('/', methods=['GET'])
def serve_dir_directory_index():
    if os.path.exists("app.py"):
        # if app.py exists we use the render function
        out = subprocess.Popen(['python3','app.py'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        stdout,stderr = out.communicate()
        return stdout if out.returncode == 0 else f"<pre style='color: red;'>{stdout.decode('utf-8')}</pre>"
    if os.path.exists("index.html"):
        return send_from_directory(static_file_dir, 'index.html')
    else:
        return "<h1 align='center'>404</h1><h2 align='center'>Missing index.html file</h2><p align='center'><img src='https://github.com/4GeeksAcademy/html-hello/blob/main/.vscode/rigo-baby.jpeg?raw=true' /></p>"

# Serving any other image
@app.route('/<path:path>', methods=['GET'])
def serve_any_other_file(path):
    if not os.path.isfile(os.path.join(static_file_dir, path)):
        path = os.path.join(path, 'index.html')
    response = send_from_directory(static_file_dir, path)
    response.cache_control.max_age = 0 # avoid cache memory
    return response

app.run(host='0.0.0.0',port=3000, debug=True, extra_files=['./',])
