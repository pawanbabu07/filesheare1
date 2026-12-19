import os
import json
import urllib.request
from flask import Flask, request, redirect, url_for, render_template_string, abort
from werkzeug.utils import secure_filename
import cloudinary
import cloudinary.uploader
import cloudinary.api

app = Flask(__name__)

ALLOWED_EXTENSIONS = {'pdf', 'c', 'cpp', 'py', 'jpg', 'jpeg', 'png'}
IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png'}

cloudinary.config(
    cloud_name=os.environ.get("CLOUDINARY_CLOUD_NAME"),
    api_key=os.environ.get("CLOUDINARY_API_KEY"),
    api_secret=os.environ.get("CLOUDINARY_API_SECRET"),
    secure=True
)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_room_config(secret_key):
    try:
        res = cloudinary.api.resource(f"fileshare/{secret_key}/_room.json", resource_type="raw")
        with urllib.request.urlopen(res['secure_url']) as response:
            return json.loads(response.read().decode())
    except Exception:
        return None

BASE_STYLE = """
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { background: #0f172a; color: #f8fafc; min-height: 100vh; padding: 30px 15px; display: flex; flex-direction: column; align-items: center; }
    .container { width: 100%; max-width: 680px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 24px; box-shadow: 0 10px 25px rgba(0,0,0,0.3); margin-bottom: 24px; }
    h2 { font-size: 1.4rem; margin-bottom: 8px; color: #38bdf8; }
    h3 { font-size: 1.1rem; margin-bottom: 14px; color: #cbd5e1; }
    p.sub { color: #94a3b8; font-size: 0.9rem; margin-bottom: 18px; }
    input[type="text"], input[type="password"], input[type="file"] {
        width: 100%; padding: 11px 14px; margin-bottom: 14px; border-radius: 8px;
        border: 1px solid #475569; background: #0f172a; color: #f8fafc; font-size: 0.95rem;
    }
    input:focus { outline: none; border-color: #38bdf8; }
    .btn {
        width: 100%; padding: 12px; border: none; border-radius: 8px; background: #0284c7;
        color: white; font-weight: 600; font-size: 1rem; cursor: pointer; transition: 0.2s;
    }
    .btn:hover { background: #0369a1; }
    .top-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 10px; }
    .badge-room { background: #1e293b; border: 1px solid #38bdf8; color: #38bdf8; padding: 6px 12px; border-radius: 20px; font-size: 0.85rem; }
    .link-btn { color: #38bdf8; text-decoration: none; font-size: 0.9rem; cursor: pointer; background: none; border: none; }
    .link-btn:hover { text-decoration: underline; }
    .file-list { list-style: none; }
    .file-item {
        background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 16px;
        margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
    }
    .file-info { display: flex; align-items: center; gap: 10px; word-break: break-all; }
    .ext-tag { background: #334155; color: #38bdf8; font-size: 0.72rem; font-weight: 700; padding: 3px 8px; border-radius: 6px; text-transform: uppercase; }
    .actions { display: flex; align-items: center; gap: 8px; }
    .dl-btn {
        padding: 6px 12px; background: #10b981; color: #0f172a; font-weight: 600;
        text-decoration: none; border-radius: 6px; font-size: 0.85rem;
    }
    .dl-btn:hover { background: #059669; color: white; }
    .del-form { display: flex; gap: 6px; margin: 0; }
    .del-input { width: 105px !important; padding: 6px 8px !important; margin: 0 !important; font-size: 0.85rem !important; }
    .del-btn { padding: 6px 12px; background: #ef4444; color: white; border: none; border-radius: 6px; font-size: 0.85rem; cursor: pointer; font-weight: 600; }
    .del-btn:hover { background: #dc2626; }
    .msg { padding: 10px 14px; border-radius: 8px; margin-top: 12px; font-size: 0.9rem; }
    .err { background: rgba(239,68,68,0.15); border: 1px solid #ef4444; color: #fca5a5; }
    .ok { background: rgba(16,185,129,0.15); border: 1px solid #10b981; color: #6ee7b7; }
</style>
"""

HOME_TEMPLATE = f"""
<!DOCTYPE html>
<html>
<head>
    <title>FileShare Vault — Create Room</title>
    {BASE_STYLE}
</head>
<body>
    <div class="container" style="max-width: 460px; margin-top: 40px;">
        <div class="card">
            <h2>Naya File Vault Banayein</h2>
            <p class="sub">Apna private URL secret key aur file delete key set karein.</p>
            <form method="POST">
                <input type="text" name="room_key" placeholder="Secret URL Key (e.g. myvault99)" pattern="[A-Za-z0-9_-]+" title="Sirf letters, numbers, - ya _ use karein" required>
                <input type="password" name="delete_key" placeholder="Delete Key (e.g. del123)" required>
                <button type="submit" class="btn">Create Private Room</button>
            </form>
            {{% if error %}}<div class="msg err">{{{{ error }}}}</div>{{% endif %}}
        </div>
    </div>
</body>
</html>
"""

VAULT_TEMPLATE = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Vault: {{{{ secret_key }}}}</title>
    {BASE_STYLE}
</head>
<body>
    <div class="container">
        <div class="top-bar">
            <span class="badge-room">Room: /{{{{ secret_key }}}}</span>
            <div>
                <button class="link-btn" onclick="copyUrl()">Copy Room URL</button> &nbsp;|&nbsp;
                <a class="link-btn" href="{{{{ url_for('home') }}}}">+ Naya Room</a>
            </div>
        </div>

        <div class="card">
            <h2>File Upload Karein</h2>
            <p class="sub">Supported formats: PDF, C, C++, Python (.py), JPG, PNG</p>
            <form method="POST" enctype="multipart/form-data">
                <input type="file" name="file" accept=".pdf,.c,.cpp,.py,.jpg,.jpeg,.png" required>
                <button type="submit" class="btn">Upload to Cloud</button>
            </form>
            {{% if error %}}<div class="msg err">{{{{ error }}}}</div>{{% endif %}}
            {{% if success %}}<div class="msg ok">{{{{ success }}}}</div>{{% endif %}}
        </div>

        <h3>Uploaded Files ({{{{ files|length }}}})</h3>
        <ul class="file-list">
            {{% for file in files %}}
                <li class="file-item">
                    <div class="file-info">
                        <span class="ext-tag">{{{{ file.ext }}}}</span>
                        <span>{{{{ file.name }}}}</span>
                    </div>
                    <div class="actions">
                        <a class="dl-btn" href="{{{{ file.url }}}}" target="_blank" download="{{{{ file.name }}}}">Download</a>
                        <form class="del-form" method="POST" action="{{{{ url_for('delete_file', secret_key=secret_key) }}}}">
                            <input type="hidden" name="public_id" value="{{{{ file.public_id }}}}">
                            <input type="hidden" name="res_type" value="{{{{ file.res_type }}}}">
                            <input type="hidden" name="file_name" value="{{{{ file.name }}}}">
                            <input class="del-input" type="password" name="del_key" placeholder="Delete Key" required>
                            <button class="del-btn" type="submit">Delete</button>
                        </form>
                    </div>
                </li>
            {{% else %}}
                <li class="file-item" style="color: #94a3b8; justify-content: center;">Abhi is room mein koi file nahi hai.</li>
            {{% endfor %}}
        </ul>
    </div>
    <script>
        function copyUrl() {{
            navigator.clipboard.writeText(window.location.href);
            alert("Room URL copy ho gaya: " + window.location.href);
        }}
    </script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def home():
    error = None
    if request.method == 'POST':
        room_key = secure_filename(request.form.get('room_key', '').strip())
        delete_key = request.form.get('delete_key', '').strip()
        
        if not room_key or not delete_key:
            error = "Dono keys bharna zaroori hai."
        elif get_room_config(room_key) is not None:
            error = "Yeh Room Key pehle se li ja chuki hai! Koi doosri key chunein."
        else:
            config_bytes = json.dumps({'delete_key': delete_key}).encode('utf-8')
            cloudinary.uploader.upload(
                config_bytes,
                public_id=f"fileshare/{room_key}/_room.json",
                resource_type="raw",
                overwrite=True
            )
            return redirect(url_for('vault', secret_key=room_key))
            
    return render_template_string(HOME_TEMPLATE, error=error)

@app.route('/<secret_key>', methods=['GET', 'POST'])
def vault(secret_key):
    room_cfg = get_room_config(secret_key)
    if room_cfg is None:
        abort(404)
        
    error = request.args.get('error')
    success = request.args.get('success')
    
    if request.method == 'POST':
        file = request.files.get('file')
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            ext = filename.rsplit('.', 1)[1].lower()
            res_type = "image" if ext in IMAGE_EXTENSIONS else "raw"
            pub_id = f"fileshare/{secret_key}/{filename}"
            
            cloudinary.uploader.upload(
                file,
                public_id=pub_id,
                resource_type=res_type,
                overwrite=True
            )
            return redirect(url_for('vault', secret_key=secret_key, success="File upload ho gayi!"))
        else:
            error = "Sirf PDF, C, C++, Python, aur JPG/PNG files allowed hain!"
            
    files = []
    for r_type in ['image', 'raw']:
        res = cloudinary.api.resources(type="upload", prefix=f"fileshare/{secret_key}/", resource_type=r_type, max_results=100)
        for item in res.get('resources', []):
            name = item['public_id'].split('/')[-1]
            if name == '_room.json':
                continue
            if r_type == 'image' and '.' not in name:
                name = f"{name}.{item.get('format', 'jpg')}"
            ext = name.rsplit('.', 1)[1].lower() if '.' in name else 'file'
            files.append({
                'name': name,
                'ext': ext,
                'url': item['secure_url'],
                'public_id': item['public_id'],
                'res_type': r_type
            })
            
    return render_template_string(VAULT_TEMPLATE, files=files, error=error, success=success, secret_key=secret_key)

@app.route('/<secret_key>/delete', methods=['POST'])
def delete_file(secret_key):
    room_cfg = get_room_config(secret_key)
    if room_cfg is None:
        abort(404)
        
    entered_key = request.form.get('del_key')
    if entered_key != room_cfg.get('delete_key'):
        return redirect(url_for('vault', secret_key=secret_key, error="Galat Delete Key!"))
        
    pub_id = request.form.get('public_id')
    res_type = request.form.get('res_type')
    file_name = request.form.get('file_name')
    
    if pub_id and pub_id.startswith(f"fileshare/{secret_key}/") and not pub_id.endswith('_room.json'):
        cloudinary.uploader.destroy(pub_id, resource_type=res_type)
        return redirect(url_for('vault', secret_key=secret_key, success=f"'{file_name}' delete ho gayi."))
        
    return redirect(url_for('vault', secret_key=secret_key, error="File delete nahi ho saki."))
