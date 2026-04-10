from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime

from qrapp.database import get_db
from qrapp import models

router = APIRouter(prefix="/guard", tags=["guard"])


# модель для запроса проверки
class QRCheckRequest(BaseModel):
    code: str

# модель для ответа
class QRCheckResponse(BaseModel):
    success: bool
    user_name: str = None
    reason: str = None


@router.post("/check", response_model=QRCheckResponse)
def check_qr_code(request: QRCheckRequest, db: Session = Depends(get_db)):
    qr = db.query(models.QRCode).filter(models.QRCode.code == request.code).first()

    if not qr:
        return QRCheckResponse(success=False, reason="Код не найден")
    if qr.is_used:
        return QRCheckResponse(success=False, reason="Код уже использован")
    if qr.expires_at < datetime.now():
        return QRCheckResponse(success=False, reason="Срок действия истёк")

    qr.is_used = True
    db.commit()

    user = db.query(models.User).filter(models.User.id == qr.user_id).first()
    return QRCheckResponse(success=True, user_name=user.full_name if user else "Неизвестный")


@router.get("/", response_class=HTMLResponse)
async def guard_page():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Пост охраны — сканер QR</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', sans-serif; }
            body { background: #1a1a2e; min-height: 100vh; display: flex; justify-content: center; align-items: center; padding: 15px; }
            .container { max-width: 600px; width: 100%; background: white; border-radius: 30px; box-shadow: 0 25px 50px rgba(0,0,0,0.3); overflow: hidden; }

            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 25px; text-align: center; }
            .header h1 { font-size: 2em; margin-bottom: 5px; }
            .header p { opacity: 0.9; font-size: 0.9em; }

            .content { padding: 25px; }

           
            .camera-button-container { text-align: center; margin-bottom: 20px; }
            .camera-button {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 15px 30px;
                border-radius: 50px;
                font-size: 18px;
                font-weight: 600;
                cursor: pointer;
                box-shadow: 0 10px 20px rgba(102,126,234,0.3);
                transition: all 0.3s;
                border: 2px solid white;
            }
            .camera-button:hover { transform: translateY(-3px); box-shadow: 0 15px 30px rgba(102,126,234,0.4); }

            
            .scanner-container { 
                background: #f8f9fa; 
                border-radius: 20px; 
                padding: 20px; 
                margin-bottom: 20px; 
                border: 3px dashed #667eea;
                display: none; /* Скрыто по умолчанию */
            }
            #reader { width: 100%; border-radius: 15px; overflow: hidden; background: white; }

         
            .manual-section { background: #f8f9fa; border-radius: 20px; padding: 20px; }
            .manual-section h3 { color: #333; margin-bottom: 15px; display: flex; align-items: center; gap: 8px; }
            input, button { width: 100%; padding: 15px; margin: 8px 0; border: 2px solid #e0e0e0; border-radius: 15px; font-size: 16px; transition: all 0.3s; }
            input:focus { outline: none; border-color: #667eea; box-shadow: 0 0 0 3px rgba(102,126,234,0.2); }
            button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; font-weight: 600; cursor: pointer; }
            button:hover { transform: translateY(-2px); box-shadow: 0 10px 20px rgba(102,126,234,0.3); }

         
            .result-card { margin-top: 20px; padding: 25px; border-radius: 20px; text-align: center; animation: slideIn 0.3s; }
            @keyframes slideIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }

            .access-granted { background: #d4edda; color: #155724; border-left: 5px solid #28a745; }
            .access-denied { background: #f8d7da; color: #721c24; border-left: 5px solid #dc3545; }

            .access-granted h2, .access-denied h2 { margin-bottom: 10px; }
            .access-granted .icon, .access-denied .icon { font-size: 50px; margin-bottom: 10px; }
        </style>
        <script src="/static/html5-qrcode.min.js"></script>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Страница для охранника</h1>
                <p>Сканирование QR-кодов доступа</p>
            </div>

            <div class="content">
                <div class="camera-button-container">
                    <button class="camera-button" onclick="startCamera()">
                        Включить камеру
                    </button>
                </div>

                <div class="scanner-container" id="scannerContainer">
                    <div id="reader"></div>
                    <p style="text-align: center; margin-top: 10px; color: #666;">
                        Наведите камеру на QR-код
                    </p>
                </div>

                <div class="manual-section">
                    <h3>Ручной ввод</h3>
                    <input type="text" id="manualCode" placeholder="Введите код из QR">
                    <button onclick="checkManualCode()">Проверить</button>
                </div>

                <div id="resultArea"></div>
            </div>
        </div>

        <script>
            let html5QrcodeScanner = null;
            let isScanning = false;

            async function startCamera() {
                const scannerContainer = document.getElementById('scannerContainer');

                try {
                    const stream = await navigator.mediaDevices.getUserMedia({ video: true });

                    stream.getTracks().forEach(track => track.stop());

                    scannerContainer.style.display = 'block';

                    if (html5QrcodeScanner) {
                        await html5QrcodeScanner.clear();
                    }

                    html5QrcodeScanner = new Html5QrcodeScanner(
                        "reader", 
                        { 
                            fps: 10,
                            qrbox: { width: 250, height: 250 },
                            aspectRatio: 1.0
                        },
                        false
                    );

                    html5QrcodeScanner.render(onScanSuccess, onScanFailure);
                    isScanning = true;

                } catch (err) {
                    alert('Ошибка доступа к камере: ' + err.message);
                    console.error(err);
                }
            }

            function onScanSuccess(decodedText, decodedResult) {
                if (html5QrcodeScanner && isScanning) {
                    html5QrcodeScanner.clear();
                    isScanning = false;
                    document.getElementById('scannerContainer').style.display = 'none';
                }

                checkQRCode(decodedText);
            }

            function onScanFailure(error) {
                console.warn('Ошибка сканирования:', error);
            }

            async function checkQRCode(code) {
                const resultDiv = document.getElementById('resultArea');

                try {
                    const res = await fetch('/guard/check', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({code: code})
                    });

                    const data = await res.json();

                    if (data.success) {
                        resultDiv.innerHTML = `
                            <div class="result-card access-granted">
                                <div class="icon"></div>
                                <h2>ДОСТУП РАЗРЕШЁН</h2>
                                <p style="font-size: 1.2em; margin: 10px 0;"><strong>${data.user_name}</strong></p>
                                <p>${new Date().toLocaleTimeString()}</p>
                            </div>
                        `;

                        setTimeout(() => {
                            resultDiv.innerHTML = '';
                        }, 3000);
                    } else {
                        resultDiv.innerHTML = `
                            <div class="result-card access-denied">
                                <div class="icon"></div>
                                <h2>ДОСТУП ЗАПРЕЩЁН</h2>
                                <p style="font-size: 1.1em; margin: 10px 0;">${data.reason || 'Недействительный код'}</p>
                                <p>${new Date().toLocaleTimeString()}</p>
                            </div>
                        `;

                        setTimeout(() => {
                            resultDiv.innerHTML = '';
                        }, 3000);
                    }
                } catch (error) {
                    console.error('Ошибка:', error);
                    resultDiv.innerHTML = `
                        <div class="result-card access-denied">
                            <div class="icon"></div>
                            <h2>ОШИБКА СОЕДИНЕНИЯ</h2>
                            <p>Проверьте подключение к серверу</p>
                        </div>
                    `;
                }
            }

            async function checkManualCode() {
                const code = document.getElementById('manualCode').value;
                if (!code) {
                    alert('Введите код');
                    return;
                }
                await checkQRCode(code);
                document.getElementById('manualCode').value = '';
            }
        </script>
    </body>
    </html>
    """