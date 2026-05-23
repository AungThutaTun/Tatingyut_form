import os
import sqlite3
from flask import Flask, request, render_template, url_for, render_template_string, redirect, send_from_directory
from payment_processor import init_db, save_pending_ticket, approve_ticket_logic

app = Flask(__name__)

# 💡 PythonAnywhere အတွက် လမ်းကြောင်းကို အသေ သတ်မှတ်ပေးခြင်း
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ဒေတာဘေ့စ်ကို လမ်းကြောင်းအပြည့်အစုံဖြင့် စတင်ခြင်း
init_db()

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/payment', methods=['POST'])
def payment():
    user_lang = request.form.get('lang', 'mm')
    return render_template(
        'payment.html', 
        lang=user_lang, 
        name=request.form.get('name'), 
        phone=request.form.get('phone'), 
        university=request.form.get('university'), 
        ticket_type=request.form.get('ticket_type')
    )

@app.route('/generate_ticket', methods=['POST'])
def generate_ticket():
    user_data = {
        'name': request.form.get('name'),
        'university': request.form.get('university'),
        'ticket_type': request.form.get('ticket_type'),
        'phone': request.form.get('phone', 'UNKNOWN')  
    }
    
    screenshot_file = request.files.get('screenshot')
    if not screenshot_file or screenshot_file.filename == '':
        return "ငွေလွှဲပြီးကြောင်း Screenshot တင်ရန် လိုအပ်ပါသည်ဗျာ။ <a href='/'>ပြန်သွားရန်</a>"
    
    # 💡 စက်ထဲသိမ်းမည့် absolute path နှင့် database ထဲထည့်မည့် relative path ကို ခွဲခြားခြင်း
    filename = f"{user_data['name']}_{screenshot_file.filename}"
    full_upload_path = os.path.join(UPLOAD_FOLDER, filename)
    screenshot_file.save(full_upload_path)
    
    # DB ထဲသို့ လမ်းကြောင်းအမှန် ထည့်ရန်
    db_screenshot_path = f"uploads/{filename}"
    
    result = save_pending_ticket(user_data, db_screenshot_path)
    
    return f"""
        <div style="text-align: center; margin-top: 50px; font-family: 'Segoe UI', sans-serif; max-width: 450px; margin-left: auto; margin-right: auto; padding: 30px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); border-radius: 10px; background: white;">
            <h2 style="color: #ffc107;">⏱️ တင်သွင်းမှု အောင်မြင်ပါသည်</h2>
            <p style="text-align: left; line-height: 1.6; color: #555;">{result['message']}</p>
            <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; text-align: left; margin: 20px 0; border-left: 5px solid #ffc107;">
                <strong>Name:</strong> {user_data['name']}<br>
                <strong>Ticket Type:</strong> {user_data['ticket_type']}<br>
                <strong>Phone:</strong> {user_data['phone']}
            </div>
            <p style="font-size: 13px; color: #777;">Admin မှ စစ်ဆေးအတည်ပြုပြီးပါက လက်မှတ်အဖြစ် ပြောင်းလဲသွားမည် ဖြစ်သည်။</p>
            <a href="/" style="display: inline-block; padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">စာမျက်နှာအစသို့ ပြန်သွားရန်</a>
        </div>
    """

@app.route('/admin/dashboard', methods=['GET', 'POST'])
def admin_dashboard():
    db_path = os.path.join(BASE_DIR, 'ticket_system.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, university, ticket_type, phone, screenshot_path, status, qr_code_path FROM tickets ORDER BY id DESC")
    all_tickets = cursor.fetchall()
    conn.close()
    
    return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admin Approval Dashboard</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body { font-family: 'Segoe UI', sans-serif; background: #f4f6f9; margin: 0; padding: 20px; }
                .container { max-width: 1000px; margin: 0 auto; background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
                h2 { color: #1e3c72; border-bottom: 2px solid #1e3c72; padding-bottom: 10px; }
                table { width: 100%; border-collapse: collapse; margin-top: 20px; }
                th, td { padding: 12px; border: 1px solid #ddd; text-align: left; font-size: 14px; }
                th { background-color: #1e3c72; color: white; }
                tr:nth-child(even) { background-color: #f9f9f9; }
                .badge-pending { background: #ffc107; color: black; padding: 4px 8px; border-radius: 3px; font-weight: bold; }
                .badge-approved { background: #28a745; color: white; padding: 4px 8px; border-radius: 3px; font-weight: bold; }
                .btn-view { background: #17a2b8; color: white; padding: 6px 10px; border: none; border-radius: 4px; text-decoration: none; font-size: 12px; }
                .btn-approve { background: #28a745; color: white; padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
                input[type="text"] { padding: 6px; border: 1px solid #ccc; border-radius: 4px; width: 120px; }
            </style>
        </head>
        <body>
            <div class="container">
                <h2>🎟️ Admin Manual Ticket Approval Dashboard</h2>
                <table>
                    <tr>
                        <th>ID</th>
                        <th>ကျောင်းသားအမည်</th>
                        <th>ဖုန်းနံပါတ်</th>
                        <th>လက်မှတ်</th>
                        <th>ငွေလွှဲပြေစာပုံ</th>
                        <th>အခြေအနေ</th>
                        <th>လုပ်ဆောင်ချက် / QR</th>
                    </tr>
                    {% for row in tickets %}
                    <tr>
                        <td>{{ row[0] }}</td>
                        <td><strong>{{ row[1] }}</strong><br><small style="color:#666;">{{ row[2] }}</small></td>
                        <td>{{ row[3] }}</td>
                        <td>{{ row[4] }}</td>
                        <td><a href="/{{ row[5] }}" target="_blank" class="btn-view">📸 ပုံကြည့်ရန်</a></td>
                        <td>
                            {% if row[6] == 'Pending' %}
                                <span class="badge-pending">Pending</span>
                            {% else %}
                                <span class="badge-approved">Approved ✅</span>
                            {% endif %}
                        </td>
                        <td>
                            {% if row[6] == 'Pending' %}
                            <form action="/admin/approve/{{ row[0] }}" method="POST" style="display:flex; gap:5px;">
                                <input type="text" name="tx_id" placeholder="TX ID ရိုက်ပါ" required>
                                <button type="submit" class="btn-approve">Approve</button>
                            </form>
                            {% else %}
                                <a href="/static/qrcodes/qr_{{ row[0] }}.png" target="_blank" style="color:#28a745; font-weight:bold; text-decoration:none;">🔍 QR Code ကြည့်ရန်</a>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </body>
        </html>
    """, tickets=all_tickets)

@app.route('/admin/approve/<int:ticket_id>', methods=['POST'])
def admin_approve(ticket_id):
    tx_id = request.form.get('tx_id', '').strip()
    if tx_id:
        approve_ticket_logic(ticket_id, tx_id)
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)