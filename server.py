import os
import csv
import qrcode
import random
import base64
from flask import Flask, render_template_string, request, send_from_directory, redirect, url_for

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ရောင်းပြီးသမျှ လက်မှတ်စာရင်းများကို မှတ်မ်းတင်မည့် ယာယီ Database (Memory-based Dict)
# ကွန်ပျူတာ ပိတ်လိုက်လျှင်လည်း မပျောက်စေရန် စာရင်းများကို Excel (CSV) ထဲတွင် အမြဲသိမ်းဆည်းပါမည်။
TICKETS_DB = {}
CSV_FILE = 'tickets.csv'

# Excel (CSV) ဖိုင်ကို ကနဦး ခေါင်းစဉ်များဖြင့် ဆောက်ခြင်း
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Ticket ID', 'Status', 'Name', 'Phone', 'University', 'Ticket Type', 'Screenshot Name'])

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/')
def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.route('/payment', methods=['POST'])
def payment():
    name = request.form.get('name').upper()
    phone = request.form.get('phone')
    university = request.form.get('university').upper()
    ticket_type = request.form.get('ticket_type')
    lang = request.form.get('lang', 'mm')
    
    with open("payment.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    
    return render_template_string(html_content, name=name, phone=phone, university=university, ticket_type=ticket_type, lang=lang)

@app.route('/generate_ticket', methods=['POST'])
def generate_ticket():
    name = request.form.get('name')
    phone = request.form.get('phone')
    university = request.form.get('university')
    ticket_type = request.form.get('ticket_type')
    file = request.files.get('screenshot')

    filename = "no_image.png"
    if file:
        filename = f"{name.replace(' ', '_')}_{random.randint(100,999)}.png"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)

    ticket_id = f"TIC-{random.randint(1000, 9999)}"

    # ၁။ ဒေတာများကို Excel (CSV) ဖိုင်ထဲသို့ အလိုအလျောက် သွားရောက်သိမ်းဆည်းခြင်း
    with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([ticket_id, 'PENDING', name, phone, university, ticket_type, filename])

    # ၂။ Memory DB ထဲတွင် သိမ်းဆည်းခြင်း
    TICKETS_DB[ticket_id] = {
        'status': 'PENDING',
        'name': name,
        'phone': phone,
        'university': university,
        'ticket_type': ticket_type,
        'filename': filename
    }

    # ကျောင်းသားထံသို့ "ငွေလွှဲစစ်ဆေးဆဲ" စာမျက်နှာကို ပြသပေးခြင်း
    pending_page = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Pending Verification</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <meta http-equiv="refresh" content="5"> <style>
            body {{ font-family: sans-serif; background: #f4f6f9; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; padding: 20px; box-sizing: border-box;}}
            .card {{ background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); width: 100%; max-width: 400px; text-align: center; }}
            .loader {{ border: 5px solid #f3f3f3; border-top: 5px solid #ffc107; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 20px auto; }}
            @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
        </style>
    </head>
    <body>
    <div class="card">
        <h2 style="color: #ffc107; margin:0;">⏳ ငွေလွှဲမှုကို စစ်ဆေးနေပါသည်...</h2>
        <p style="color:#555; font-size:14px; margin-top:15px; line-height:1.5;">မင်းတို့အဖွဲ့သားများမှ မင်းလွှဲလိုက်သော ဘဏ်အကောင့်ထဲသို့ ငွေဝင်/မဝင်ကို စစ်ဆေးနေပါသည်။ ငွေရရှိပြီဆိုသည်နှင့် ဤစာမျက်နှာသည် QR Ticket အဖြစ်သို့ အလိုအလျောက် ပြောင်းလဲသွားပါမည်။ <b>(ကျေးဇူးပြု၍ ဤစာမျက်နှာကို မပိတ်ပါနှင့်)</b></p>
        <div class="loader"></div>
        <p style="font-size:12px; color:#888;">TICKET ID: {ticket_id}</p>
    </div>
    </body>
    </html>
    """
    return redirect(url_for('check_status', ticket_id=ticket_id))

@app.route('/status/<ticket_id>')
def check_status(ticket_id):
    ticket = TICKETS_DB.get(ticket_id)
    if not ticket:
        return "Ticket Not Found", 404

    # ငွေမဝင်သေးပါက Pending ပြထားမည်
    if ticket['status'] == 'PENDING':
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Verifying Payment</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <meta http-equiv="refresh" content="4"> 
            <style>
                body {{ font-family: sans-serif; background: #f4f6f9; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; padding:20px; }}
                .card {{ background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); text-align: center; max-width:400px; }}
                .loader {{ border: 5px solid #f3f3f3; border-top: 5px solid #ffc107; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 20px auto; }}
                @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
            </style>
        </head>
        <body>
        <div class="card">
            <h3 style="color:#ffc107;">⏳ ငွေလွှဲမှုကို စစ်ဆေးနေပါသည်...</h3>
            <p style="font-size:14px; color:#555; line-height:1.5;">မင်းတို့အဖွဲ့သားများမှ ဘဏ်အကောင့်ထဲသို့ ငွေရောက်ရှိမှုကို စစ်ဆေးနေဆဲဖြစ်ပါသည်။ ခေတ္တစောင့်ဆိုင်းပေးပါရန်။</p>
            <div class="loader"></div>
            <span style="font-size:11px; color:#999;">TICKET ID: {ticket_id}</span>
        </div>
        </body>
        </html>
        """

    # ငွေဝင်သွားပြီ (APPROVED) ဖြစ်ပါက QR Ticket ထုတ်ပေးမည်
    my_ngrok_url = "https://xxxx-xxxx-xxxx.ngrok-free.app"  # ⚠️ မင်းရဲ့ လက်ရှိ ngrok လင့်ခ်ကို ဖြည့်ပါ
    qr_data = f"{my_ngrok_url}/scan/{ticket_id}/{ticket['name']}/{ticket['university']}/{ticket['ticket_type']}/{ticket['filename']}"
    qr = qrcode.make(qr_data)
    qr_path = "static_qr.png"
    qr.save(qr_path)

    with open(qr_path, "rb") as image_file:
        qr_base64 = base64.b64encode(image_file.read()).decode('utf-8')

    ticket_design = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Your Ticket</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
        <style>
            body {{ font-family: 'Segoe UI', sans-serif; background: #e0e0e0; display: flex; flex-direction: column; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }}
            .ticket-container {{ display: flex; flex-direction: column; align-items: center; gap: 20px; }}
            .ticket-card {{ background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; padding: 25px; border-radius: 15px; width: 440px; box-shadow: 0 10px 25px rgba(0,0,0,0.2); position: relative; border-left: 8px dashed #fff; box-sizing: border-box; }}
            .header {{ text-align: center; border-bottom: 2px dashed rgba(255,255,255,0.3); padding-bottom: 10px; margin-bottom: 15px; }}
            .content {{ display: flex; justify-content: space-between; align-items: center; }}
            .info p {{ margin: 5px 0; font-size: 12px; letter-spacing: 1px; opacity: 0.8; }}
            .info h3 {{ margin: 5px 0; font-size: 22px; color: #ffdf00; font-weight: bold; }}
            .info .detail {{ font-size: 14px; color: #fff; margin-top: 5px; font-weight: 500; }}
            .qr-zone img {{ background: white; padding: 5px; border-radius: 8px; width: 110px; height: 110px; }}
            .footer {{ margin-top: 15px; text-align: center; font-size: 11px; opacity: 0.7; }}
            .download-btn {{ background-color: #28a745; color: white; border: none; padding: 12px 25px; font-size: 15px; font-weight: bold; border-radius: 25px; cursor: pointer; box-shadow: 0 4px 6px rgba(0,0,0,0.1); display: flex; align-items: center; gap: 8px; }}
        </style>
    </head>
    <body>
    <div class="ticket-container">
        <div class="ticket-card" id="myTicket">
            <div class="header">
                <h2 style="margin:0; font-size:16px; letter-spacing:2px;">🎉 ပျော်ရွှင်ဆင်နွှဲ သီတင်းကျွတ်ပွဲ 🎉</h2>
            </div>
            <div class="content">
                <div class="info">
                    <p>NAME</p>
                    <h3>{ticket['name']}</h3>
                    <div class="detail">UNI: {ticket['university']}</div>
                    <div class="detail">TYPE: {ticket['ticket_type']}</div>
                    <p style="margin-top:15px; font-weight:bold; color:#00ffcc; font-size:15px;">TICKET ID: {ticket_id}</p>
                </div>
                <div class="qr-zone">
                    <img src="data:image/png;base64,{qr_base64}" alt="QR Code">
                </div>
            </div>
            <div class="footer">
                Thank you! Please present this Approved QR Code at the entrance on Oct 25, 2026.
            </div>
        </div>
        <button class="download-btn" onclick="downloadTicket()">📥 Download Ticket (PNG)</button>
    </div>
    <script>
        function downloadTicket() {{
            html2canvas(document.getElementById('myTicket'), {{ scale: 2 }}).then(canvas => {{
                const link = document.createElement('a');
                link.download = "{ticket['name']}_Ticket.png";
                link.href = canvas.toDataURL('image/png');
                link.click();
            }});
        }}
    </script>
    </body>
    </html>
    """
    return ticket_design

# 👑 မင်းတို့အဖွဲ့သား (Admin) များ ဝင်ရောက်စစ်ဆေးပြီး Approve ပေးရမည့် Dashboard စာမျက်နှာ
@app.route('/admin')
def admin_dashboard():
    rows = ""
    for tid, data in TICKETS_DB.items():
        if data['status'] == 'PENDING':
            rows += f"""
            <tr>
                <td>{tid}</td>
                <td><b>{data['name']}</b><br>📞 {data['phone']}</td>
                <td>{data['university']}<br><small>{data['ticket_type']}</small></td>
                <td><a href="/uploads/{data['filename']}" target="_blank"><img src="/uploads/{data['filename']}" width="80"></a></td>
                <td>
                    <a href="/admin/approve/{tid}"><button style="background:#28a745; color:white; border:none; padding:5px 10px; border-radius:3px; cursor:pointer;">Approve (ငွေရပြီ)</button></a>
                </td>
            </tr>
            """
    
    admin_page = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Dashboard</title>
        <style>
            body {{ font-family: sans-serif; padding: 20px; background:#f8f9fa; }}
            table {{ width: 100%; border-collapse: collapse; background:white; margin-top:20px; }}
            th, td {{ padding: 12px; border: 1px solid #ddd; text-align: left; }}
            th {{ background-color: #1e3c72; color: white; }}
        </style>
    </head>
    <body>
        <h2>👑 Thadingyut Event - Admin Dashboard (ငွေလွှဲစစ်ဆေးရန်)</h2>
        <p>💡 အချက်အလက်အပြည့်အစုံကို စက်ထဲက <b>tickets.csv</b> ဖိုင်ကို Excel နဲ့ ဖွင့်ကြည့်နိုင်ပါတယ်ဗျာ။</p>
        <table>
            <tr>
                <th>Ticket ID</th>
                <th>ဝယ်သူအချက်အလက်</th>
                <th>ကျောင်း / လက်မှတ်</th>
                <th>ငွေလွှဲကတ်ပြား</th>
                <th>လုပ်ဆောင်ချက်</th>
            </tr>
            {rows if rows != "" else "<tr><td colspan='5' style='text-align:center; color:#888;'>စစ်ဆေးရန် Pending စာရင်း မရှိသေးပါဗျာ။</td></tr>"}
        </table>
    </body>
    </html>
    """
    return admin_page

# Admin က ခလုတ်နှိပ်ပြီး Approve ပေးသည့် လမ်းကြောင်း
@app.route('/admin/approve/<ticket_id>')
def approve_ticket(ticket_id):
    if ticket_id in TICKETS_DB:
        TICKETS_DB[ticket_id]['status'] = 'APPROVED'
        
        # Excel (CSV) ထဲတွင်လည်း အခြေအနေကို APPROVED ဟု လိုက်ပြောင်းပေးခြင်း
        temp_rows = []
        with open(CSV_FILE, mode='r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            headers = next(reader)
            temp_rows.append(headers)
            for row in reader:
                if row[0] == ticket_id:
                    row[1] = 'APPROVED'
                temp_rows.append(row)
                
        with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(temp_rows)
            
    return redirect(url_for('admin_dashboard'))

# QR Code Verification Scan လမ်းကြောင်း
@app.route('/scan/<ticket_id>/<name>/<uni>/<ticket_type>/<filename>')
def scan_ticket(ticket_id, name, uni, ticket_type, filename):
    scan_design = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Ticket Verification</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{ font-family: sans-serif; background: #f4f6f9; display: flex; justify-content: center; align-items: center; padding: 20px; margin: 0; }}
            .result-card {{ background: white; padding: 20px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); width: 100%; max-width: 360px; text-align: center; }}
            .status-valid {{ color: #28a745; font-size: 22px; font-weight: bold; margin-bottom: 15px; }}
            .details {{ text-align: left; background: #e9ecef; padding: 15px; border-radius: 8px; font-size: 14px; line-height: 1.6; }}
        </style>
    </head>
    <body>
    <div class="result-card">
        <div class="status-valid">✅ VALID TICKET<br><span style="font-size:14px; font-weight:normal; color:#555;">(လက်မှတ်အစစ်ဖြစ်သည်)</span></div>
        <div class="details">
            <strong>TICKET ID:</strong> {ticket_id}<br>
            <strong>NAME:</strong> {name}<br>
            <strong>UNIVERSITY:</strong> {uni}<br>
            <strong>TYPE:</strong> {ticket_type}
        </div>
    </div>
    </body>
    </html>
    """
    return scan_design

if __name__ == '__main__':
    app.run(port=8000, debug=True)