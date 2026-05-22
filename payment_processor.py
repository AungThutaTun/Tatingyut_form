import os
import sqlite3
import cv2
import easyocr
import qrcode
from PIL import Image

# 1. Database Setup (စနစ်စတင်ချိန်တွင် Database နှင့် Table ဆောက်ခြင်း)
def init_db():
    conn = sqlite3.connect('payment_system.db')
    cursor = conn.cursor()
    # payments table: ကျောင်းသားအချက်အလက်နှင့် ငွေလွှဲ ID များကို သိမ်းဆည်းရန်
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            transaction_id TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL,
            status TEXT NOT NULL,
            qr_path TEXT
        )
    ''')
    conn.commit()
    conn.close()

# 2. Receipt OCR Engine (ပြေစာပုံထဲမှ စာသားများကို ဖတ်ယူသည့် လုပ်ဆောင်ချက်)
def extract_receipt_info(image_path):
    """
    ကျောင်းသားတင်လိုက်သော ပုံမှ Transaction ID နှင့် ငွေပမာဏကို ရှာဖွေဖတ်ယူခြင်း
    """
    # EasyOCR reader ကို English ဘာသာစကားဖြင့် သတ်မှတ် (ပြေစာအများစုသည် အင်္ဂလိပ်လို ဖြစ်တတ်သည်)
    reader = easyocr.Reader(['en'])
    result = reader.readtext(image_path)
    
    detected_text = " ".join([text[1] for text in result]).lower()
    
    # ဥပမာအဖြစ် စာသားထဲကနေ Transaction ID နှင့် Amount ကို Pattern အလိုက် ရှာဖွေခြင်း
    # (လက်တွေ့တွင် ပြေစာအမျိုးအစားပေါ်မူတည်၍ logic ကို အနည်းငယ် ညှိရနိုင်သည်)
    transaction_id = None
    amount = None
    
    # ရိုးရှင်းသော စာသားရှာဖွေမှု နမူနာ
    words = detected_text.split()
    for i, word in enumerate(words):
        # ပြေစာပေါ်တွင် 'trans', 'ref', 'txid' စသည်ဖြင့် ပါဝင်တတ်သော ID ကို ရှာခြင်း
        if 'ref' in word or 'trans' in word or 'id' in word:
            if i + 1 < len(words):
                transaction_id = words[i+1].upper().replace(":", "")
        
        # ငွေပမာဏ ရှာဖွေခြင်း (ဥပမာ - Ks သို့မဟုတ် MMK ပါသော စာသားကို ရှာဖွေခြင်း)
        if 'ks' in word or 'mmk' in word or 'amount' in word:
            try:
                # ဘေးနားက ကိန်းဂဏန်းကို ယူယူခြင်း
                amount = float(words[i-1].replace(",", ""))
            except ValueError:
                continue
                
    return transaction_id, amount

# 3. Core Process (စစ်ဆေးခြင်း နှင့် QR Code ထုတ်ပေးခြင်း လုပ်ငန်းစဉ်)
def process_ticket_payment(student_id, image_path, expected_amount=50000):
    """
    ပြေစာကို စစ်ဆေးပြီး အောင်မြင်ပါက QR Code ထုတ်ပေးမည့် Main Function
    """
    # အဆင့် (က) - ပြေစာထဲက အချက်အလက်များကို OCR ဖြင့် ဖတ်ယူခြင်း
    tx_id, amount = extract_receipt_info(image_path)
    
    if not tx_id:
        return {"status": "failed", "message": "ပြေစာပေါ်မှ Transaction ID ကို ဖတ်၍ မရပါသဖြင့် ပြန်လည် တင်ပေးပါရန်။"}
    
    # အဆင့် (ခ) - Database ထဲတွင် ထို ပြေစာ ID ရှိပြီးသားလား (ထပ်နေလား) စစ်ဆေးခြင်း
    conn = sqlite3.connect('payment_system.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM payments WHERE transaction_id = ?", (tx_id,))
    existing_payment = cursor.fetchone()
    
    if existing_payment:
        conn.close()
        return {"status": "failed", "message": "ဤပြေစာသည် စနစ်ထဲတွင် အသုံးပြုပြီးသား ဖြစ်နေပါသည်။ (Duplicate Receipt)"}
    
    # အဆင့် (ဂ) - ငွေပမာဏ ကိုက်ညီမှု ရှိ၊ မရှိ စစ်ဆေးခြင်း
    # (မှတ်ချက် - OCR အမှားအယွင်း အနည်းငယ်ရှိနိုင်သဖြင့် လက်တွေ့တွင် ကိုယ်တိုင်စစ်ဆေးခွင့်ကိုပါ backend တွင် ထားသင့်သည်)
    if amount and amount < expected_amount:
        conn.close()
        return {"status": "failed", "message": f"ငွေလွှဲပမာဏ မပြည့်မီပါ။ လိုအပ်သော ပမာဏမှာ {expected_amount} ဖြစ်သည်။"}
    
    # အဆင့် (ဃ) - အချက်အလက်များ အားလုံး မှန်ကန်ပါက QR Code ထုတ်ပေးခြင်း
    # ကျောင်းသားအတွက် သီးသန့် Unique QR Data ထည့်သွင်းခြင်း
    qr_data = f"STUDENT_ID:{student_id}|TX_ID:{tx_id}|STATUS:VERIFIED"
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    qr_img = qr.make_image(fill_color="black", back_color="white")
    
    # QR Code ပုံကို သိမ်းဆည်းမည့် လမ်းကြောင်း
    qr_filename = f"static/qrcodes/qr_{student_id}_{tx_id}.png"
    os.makedirs(os.path.dirname(qr_filename), exist_ok=True)
    qr_img.save(qr_filename)
    
    # အဆင့် (င) - အောင်မြင်သော ငွေလွှဲမှုကို Database ထဲတွင် မှတ်တမ်းတင်ခြင်း
    cursor.execute('''
        INSERT INTO payments (student_id, transaction_id, amount, status, qr_path)
        VALUES (?, ?, ?, ?, ?)
    ''', (student_id, tx_id, amount if amount else expected_amount, 'SUCCESS', qr_filename))
    
    conn.commit()
    conn.close()
    
    return {
        "status": "success", 
        "message": "ငွေလွှဲမှု အောင်မြင်ပြီး QR Code ထုတ်ပေးလိုက်ပါပြီ။",
        "qr_code_path": qr_filename
    }

# --- အသုံးပြုပုံ နမူနာ (Example Execution) ---
if __name__ == "__main__":
    # စနစ်စတင်ချိန်တွင် Database ကို အရင်ဆောက်မည်
    init_db()
    
    # ကျောင်းသားတစ်ဦးမှ ပုံတင်လိုက်သည်ဟု ယူဆပါ (ဥပမာ - uploads ထဲက ပုံတစ်ပုံ)
    sample_receipt = "uploads/ZIN_KO_KO_AUNG_319.png" 
    student_code = "STU12345"
    
    # ပုံရှိမှသာ စမ်းသပ်မည့် Logic
    if os.path.exists(sample_receipt):
        result = process_student_payment(student_code, sample_receipt, expected_amount=50000)
        print("System Result:", result)
    else:
        print(f"စမ်းသပ်ရန် {sample_receipt} ဖိုင် မရှိသေးပါဗျာ။")