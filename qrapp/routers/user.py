from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
import qrcode
from io import BytesIO
import base64
from datetime import datetime

from qrapp.database import get_db
from qrapp import crud

router = APIRouter(prefix="/user", tags=["user"])


#Pydantic модель для запроса
class QRRequest(BaseModel):
    session_id: str


#Pydantic модель для ответа
class QRResponse(BaseModel):
    qr_image: str  # base64 изображения
    code: str  # сам код
    expires_at: str  # время истечения


@router.post("/generate-qr", response_model=QRResponse)
def generate_qr(request: QRRequest, db: Session = Depends(get_db)):
    user = crud.get_user_by_session_id(db, request.session_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    qr = crud.create_qr_code(db, user.id)

    qr_img = qrcode.make(qr.code)

    buffered = BytesIO()
    qr_img.save(buffered, format="PNG")
    img_base64 = base64.b64encode(buffered.getvalue()).decode()

    return QRResponse(qr_image=img_base64, code=qr.code, expires_at=qr.expires_at.strftime("%H:%M:%S"))


@router.get("/", response_class=HTMLResponse)
async def user_page():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Личный кабинет</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', sans-serif; }
            body { background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); min-height: 100vh; padding: 20px; display: flex; justify-content: center; align-items: center; }
            .container { max-width: 500px; width: 100%; background: white; border-radius: 20px; box-shadow: 0 20px 60px rgba(0,0,0,0.2); overflow: hidden; }
            .header { background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); color: white; padding: 30px; text-align: center; }
            .content { padding: 30px; }
            .card { background: #f8f9fa; border-radius: 15px; padding: 20px; margin-bottom: 20px; border-left: 5px solid #43e97b; }
            input, button { width: 100%; padding: 12px; margin: 8px 0; border: 2px solid #e0e0e0; border-radius: 10px; font-size: 16px; }
            button { background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); color: white; border: none; font-weight: 600; cursor: pointer; }
            button:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(67,233,123,0.4); }
            .qr-container { text-align: center; padding: 20px; background: white; border-radius: 10px; border: 2px dashed #43e97b; }
            .qr-image { max-width: 200px; margin: 10px auto; }
            .info { background: #e3f2fd; padding: 10px; border-radius: 8px; margin: 10px 0; font-size: 14px; }
            .hidden { display: none; }
            .nav-links { display: flex; justify-content: space-between; margin-top: 20px; }
            .nav-link { color: #43e97b; text-decoration: none; font-weight: 600; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Страница пользователя</h1>
                <p>Получите QR-код для прохода</p>
            </div>
            <div class="content">
                <div id="loginSection">
                    <div class="card">
                        <h3>Вход в систему</h3>
                        <input type="text" id="session_id" placeholder="Введите ваш Session ID">
                        <button onclick="login()">Войти</button>
                        <div id="loginResult" class="info"></div>
                    </div>
                </div>

                <div id="qrSection" class="hidden">
                    <div class="card">
                        <h3>Ваш QR-код</h3>
                        <div class="qr-container">
                            <div id="qrImage" class="qr-image"></div>
                            <p>Действителен до: <span id="expiresAt">--:--:--</span></p>
                            <p style="font-size: 12px; color: #666;" id="secretCode"></p>
                        </div>
                        <button onclick="generateQR()">Сгенерировать новый</button>
                        <button onclick="logout()" style="background: #dc3545; margin-top: 10px;">Выйти</button>
                        <div id="qrResult" class="info"></div>
                    </div>
                </div>

            </div>
        </div>

        <script>
            const savedSessionId = localStorage.getItem('session_id');
            if (savedSessionId) {
                document.getElementById('loginSection').classList.add('hidden');
                document.getElementById('qrSection').classList.remove('hidden');
                generateQR();
            }

            async function login() {
                const sessionId = document.getElementById('session_id').value;
                const resultDiv = document.getElementById('loginResult');

                if (!sessionId) {
                    resultDiv.innerHTML = 'Введите Session ID';
                    return;
                }

                localStorage.setItem('session_id', sessionId);
                document.getElementById('loginSection').classList.add('hidden');
                document.getElementById('qrSection').classList.remove('hidden');
                await generateQR();
            }

            async function generateQR() {
                const sessionId = localStorage.getItem('session_id');
                const qrImageDiv = document.getElementById('qrImage');
                const expiresSpan = document.getElementById('expiresAt');
                const codeSpan = document.getElementById('secretCode');
                const resultDiv = document.getElementById('qrResult');

                if (!sessionId) return;

                try {
                    const res = await fetch('/user/generate-qr', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({session_id: sessionId})
                    });

                    const data = await res.json();

                    if (res.ok) {
                        qrImageDiv.innerHTML = `<img src="data:image/png;base64,${data.qr_image}" style="max-width: 200px;">`;
                        expiresSpan.textContent = data.expires_at;
                        codeSpan.textContent = `Код: ${data.code}`;
                        resultDiv.innerHTML = 'Новый QR-код сгенерирован';
                    } else {
                        resultDiv.innerHTML = `Ошибка: ${data.detail}`;
                    }
                } catch (error) {
                    resultDiv.innerHTML = 'Ошибка соединения с сервером';
                }
            }

            function logout() {
                localStorage.removeItem('session_id');
                document.getElementById('loginSection').classList.remove('hidden');
                document.getElementById('qrSection').classList.add('hidden');
                document.getElementById('qrImage').innerHTML = '';
                document.getElementById('expiresAt').textContent = '--:--:--';
                document.getElementById('secretCode').textContent = '';
            }
        </script>
    </body>
    </html>
    """