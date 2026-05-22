import os
import sqlite3
from flask import Flask, request, render_template, url_for, render_template_string
from payment_processor import init_db, process_ticket_payment

app = Flask(__name__)

# လိုအပ်သော ဖိုင်တွဲများနှင့် Database ကို စတင်ခြင်း
os.makedirs('uploads', exist_ok=True)
init_db()

@app.route('/')
def index():
    # ပထမဆုံး အချက်အလက်ဖြည့်သည့် စာမျက်နှာကို ပြသခြင်း
    return render_template('index.html')

@app.route('/payment', methods=['POST'])
def payment():
    """ 
    ပထမ Form မှ ဒေတာများကို ယူပြီး ဘာသာစကားအလိုက် 
    ဒုတိယ ငွေလွှဲစာမျက်နှာ (payment.html) သို့ လက်ဆင့်ကမ်း ပို့ပေးခြင်း
    """
    user_lang = request.form.get('lang', 'mm')  # default 'mm'
    name = request.form.get('name')
    phone = request.form.get('phone')
    university = request.form.get('university')
    ticket_type = request.form.get('ticket_type')
    
    # ဒုတိယ HTML ဖိုင် (payment.html) ထဲသို့ Jinja2 Variables များ ထည့်ပေးခြင်း
    return render_template(
        'payment.html', 
        lang=user_lang, 
        name=name, 
        phone=phone, 
        university=university, 
        ticket_type=ticket_type
    )

@app.route('/generate_ticket', methods=['POST'])
def generate_ticket():
    """ 
    ဒုတိယ Form မှ ပို့လိုက်သော Screenshot ပုံနှင့် အချက်အလက်များကို 
    OCR စစ်ဆေးပြီး QR Code လက်မှတ် ထုတ်ပေးခြင်း
    """
    # Hidden Inputs များထံမှ ဒေတာကို ပြန်ယူခြင်း
    user_data = {
        'name': request.form.get('name'),
        'university': request.form.get('university'),
        'ticket_type': request.form.get('ticket_type'),
        # payment.html ထံမှ ပါလာသော ဖုန်းနံပါတ်ကို သိမ်းဆည်းခြင်း
        'phone': request.form.get('phone', 'UNKNOWN')  
    }
    
    # HTML ရှိ name="screenshot" အတိုင်း ဖိုင်ကို ဖတ်ခြင်း
    screenshot_file = request.files.get('screenshot')
    
    if not screenshot_file or screenshot_file.filename == '':
        return "ငွေလွှဲပြီးကြောင်း Screenshot တင်ရန် လိုအပ်ပါသည်ဗျာ။ <a href='/'>ပြန်သွားရန်</a>"
    
    # ပုံဖိုင်ကို uploads/ ထဲသို့ သိမ်းဆည်းခြင်း
    file_path = os.path.join('uploads', screenshot_file.filename)
    screenshot_file.save(file_path)
    
    # Engine သို့ပို့၍ စစ်ဆေးခိုင်းခြင်း
    result = process_ticket_payment(user_data, file_path)
    
    if result["status"] == "success":
        qr_url = url_for('static', filename=f"qrcodes/{os.path.basename(result['qr_code_path'])}")
        return f"""
            <div style="text-align: center; margin-top: 50px; font-family: 'Segoe UI', sans-serif; max-width: 400px; margin-left: auto; margin-right: auto; padding: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); border-radius: 10px;">
                <h2 style="color: #28a745;">{result['message']}</h2>
                <p><strong>Name:</strong> {user_data['name']}</p>
                <p><strong>Ticket Type:</strong> {user_data['ticket_type']}</p>
                <hr style="border: 0; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="font-size: 14px; color: #555;">ဤ QR Code ကို ဖုန်းထဲတွင် သိမ်းဆည်းထားပြီး ပွဲဝင်ပေါက်တွင် ပြသပေးပါရန်။</p>
                <img src="{qr_url}" alt="Ticket QR Code" style="border: 1px solid #ccc; padding: 10px; width: 220px; border-radius: 5px;"/>
                <br/><br/>
                <a href="/" style="display: inline-block; padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">စာမျက်နှာအစသို့ ပြန်သွားရန်</a>
            </div>
        """
    else:
        return f"""
            <div style="text-align: center; margin-top: 50px; font-family: 'Segoe UI', sans-serif; max-width: 400px; margin-left: auto; margin-right: auto; padding: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); border-radius: 10px;">
                <h2 style="color: #dc3545;">စစ်ဆေးမှု မအောင်မြင်ပါ</h2>
                <p style="color: #666;">{result['message']}</p>
                <br/>
                <a href="/" style="display: inline-block; padding: 10px 20px; background: #6c757d; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">ပထမစာမျက်နှာမှ ပြန်လည်ကြိုးစားရန်</a>
            </div>
        """

# ==========================================
# 🎟️ BACKUP PLAN: ADMIN SEARCH SYSTEM ROUTE
# ==========================================
@app.route('/admin/search', methods=['GET', 'POST'])
def admin_search():
    """
    ပွဲနေ့တွင် QR Code ပျောက်ဆုံးသွားသော ကျောင်းသားများကို 
    နာမည် သို့မဟုတ် ဖုန်းနံပါတ်ဖြင့် ရိုက်နှိပ်ရှာဖွေပေးနိုင်မည့် စနစ်
    """
    results = []
    search_query = ""
    
    if request.method == 'POST':
        search_query = request.form.get('query', '').strip()
        if search_query:
            conn = sqlite3.connect('ticket_system.db')
            cursor = conn.cursor()
            # နာမည် သို့မဟုတ် ဖုန်းနံပါတ်တွင် ရိုက်ထည့်လိုက်သောစာသား ပါဝင်ရုံဖြင့် ရှာပေးမည်
            cursor.execute("""
                SELECT name, university, ticket_type, transaction_id, status 
                FROM tickets 
                WHERE name LIKE ? OR phone LIKE ?
            """, (f"%{search_query}%", f"%{search_query}%"))
            results = cursor.fetchall()
            conn.close()

    # Staff များ သုံးရလွယ်ကူစေမည့် ရိုးရှင်းသေသပ်သော Admin UI ဒီဇိုင်း
    return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admin Ticket Finder</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f4f6f9; margin: 0; padding: 20px; display: flex; justify-content: center; }
                .admin-container { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); width: 100%; max-width: 500px; }
                h2 { color: #1e3c72; margin-top: 0; border-bottom: 2px solid #1e3c72; padding-bottom: 10px; }
                .search-box { display: flex; gap: 10px; margin-bottom: 20px; }
                input[type="text"] { flex: 1; padding: 12px; border: 1px solid #ccc; border-radius: 5px; font-size: 15px; }
                button { padding: 12px 20px; background: #007bff; color: white; border: none; border-radius: 5px; font-weight: bold; cursor: pointer; font-size: 15px; }
                button:hover { background: #0056b3; }
                .ticket-card { background: #f8f9fa; padding: 15px; margin-bottom: 12px; border-left: 5px solid #28a745; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
                .ticket-card p { margin: 5px 0; font-size: 14px; color: #333; }
                .status-badge { background: #28a745; color: white; padding: 2px 8px; border-radius: 3px; font-size: 12px; font-weight: bold; }
                .no-result { color: #dc3545; font-weight: bold; text-align: center; margin-top: 20px; }
            </style>
        </head>
        <body>
            <div class="admin-container">
                <h2>🎟️ Staff Ticket Finder Dashboard</h2>
                <p style="font-size: 13px; color: #666; margin-bottom: 20px;">ကျောင်းသား QR ပျောက်ကွယ်ပါက ၎င်းတို့၏ နာမည် သို့မဟုတ် ဖုန်းနံပါတ်ဖြင့် ရှာဖွေပါ၊</p>
                
                <form method="POST" class="search-box">
                    <input type="text" name="query" value="{{ query }}" placeholder="နာမည် သို့မဟုတ် ဖုန်းနံပါတ် ရိုက်ထည့်ပါ..." required autofocus>
                    <button type="submit">ရှာဖွေမည်</button>
                </form>

                {% if results %}
                    <h4 style="color: #555;">ရှာဖွေတွေ့ရှိမှု ရလဒ်များ ({{ results|length }} ခု):</h4>
                    {% for row in results %}
                        <div class="ticket-card">
                            <p><strong>အမည် (Name):</strong> <span style="font-size: 16px; color: #1e3c72;">{{ row[0] }}</span></p>
                            <p><strong>ကျောင်း (University):</strong> {{ row[1] }}</p>
                            <p><strong>လက်မှတ် (Ticket):</strong> {{ row[2] }}</p>
                            <p><strong>ငွေလွှဲအမှတ် (TX ID):</strong> <code>{{ row[3] }}</code></p>
                            <p><strong>အခြေအနေ (Status):</strong> <span class="status-badge">{{ row[4] }}</span></p>
                        </div>
                    {% endfor %}
                {% elif query %}
                    <p class="no-result">❌ "{{ query }}" ဖြင့် စာရင်းရှာမတွေ့ပါဗျာ။</p>
                {% endif %}
            </div>
        </body>
        </html>
    """, results=results, query=search_query)

if __name__ == '__main__':
    app.run(debug=True, port=5000)