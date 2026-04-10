from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from qrapp import schemas, crud
from qrapp.database import get_db

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/users/", response_model=schemas.UserOut, status_code=201)
def add_worker(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_session_id(db, user.session_id):
        raise HTTPException(status_code=400, detail="Этот session_id уже занят")
    return crud.create_user(db=db, user=user)

#поиск по сессии
@router.get("/users/by-session/{session_id}", response_model=schemas.UserOut)
def get_user_by_session(session_id: str, db: Session = Depends(get_db)):
    user = crud.get_user_by_session_id(db, session_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return user

#удалить пользователя
@router.delete("/users/by-session/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_by_session(session_id: str, db: Session = Depends(get_db)):
    user = crud.get_user_by_session_id(db, session_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    crud.delete_user(db, user)
    return None

@router.get("/", response_class=HTMLResponse)
async def admin_panel():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Админ-панель</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
            body { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; display: flex; justify-content: center; align-items: center; }
            .container { max-width: 600px; width: 100%; background: white; border-radius: 20px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); overflow: hidden; animation: slideIn 0.5s ease; }
            @keyframes slideIn { from { transform: translateY(-50px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; }
            .header h1 { font-size: 2em; margin-bottom: 10px; }
            .header p { opacity: 0.9; }
            .content { padding: 30px; }
            .card { background: #f8f9fa; border-radius: 15px; padding: 20px; margin-bottom: 25px; border-left: 5px solid #667eea; transition: transform 0.2s; }
            .card:hover { transform: translateX(5px); }
            .card h3 { color: #333; margin-bottom: 15px; display: flex; align-items: center; gap: 10px; }
            .card h3 i { color: #667eea; }
            input, button { width: 100%; padding: 12px; margin: 8px 0; border: 2px solid #e0e0e0; border-radius: 10px; font-size: 16px; transition: all 0.3s; }
            input:focus { outline: none; border-color: #667eea; box-shadow: 0 0 0 3px rgba(102,126,234,0.1); }
            button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; font-weight: 600; cursor: pointer; }
            button:hover { transform: translateY(-2px); box-shadow: 0 10px 20px rgba(102,126,234,0.3); }
            .result { margin-top: 15px; padding: 15px; border-radius: 10px; animation: fadeIn 0.3s; }
            @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
            .success { background: #d4edda; color: #155724; border-left: 5px solid #28a745; }
            .error { background: #f8d7da; color: #721c24; border-left: 5px solid #dc3545; }
            hr { border: none; border-top: 2px dashed #e0e0e0; margin: 25px 0; }
            .nav-links { display: flex; justify-content: space-between; margin-top: 20px; }
            .nav-link { color: #667eea; text-decoration: none; font-weight: 600; padding: 8px 15px; border-radius: 20px; transition: all 0.3s; }
            .nav-link:hover { background: #f0f0f0; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Админ-панель</h1>
                <p>Управление доступом сотрудников (можно через dbbrowser)</p>
            </div>
            <div class="content">
                <div class="card">
                    <h3><i></i> Добавить работника</h3>
                    <input type="text" id="session_id" placeholder="Session ID (например 100001)">
                    <input type="text" id="full_name" placeholder="ФИО полностью">
                    <button onclick="addWorker()">Добавить</button>
                    <div id="addResult" class="result"></div>
                </div>

                <div class="card">
                    <h3><i></i> Найти работника по Session ID</h3>
                    <input type="text" id="session_id_search" placeholder="Введите Session ID (например 100001)">
                    <button onclick="findWorker()">Найти</button>
                    <div id="findResult" class="result"></div>
                </div>

                <div class="card">
                    <h3><i></i> Удалить работника</h3>
                    <input type="text" id="session_id_delete" placeholder="Введите Session ID для удаления">
                    <button onclick="deleteWorker()" style="background: #dc3545;">Удалить</button>
                    <div id="deleteResult" class="result"></div>
                </div>

                <hr>

            </div>
        </div>

        <script>
            async function addWorker() {
                const session_id = document.getElementById('session_id').value;
                const full_name = document.getElementById('full_name').value;
                const resultDiv = document.getElementById('addResult');

                if (!session_id || !full_name) {
                    resultDiv.innerHTML = '<div class="error">Заполните все поля</div>';
                    return;
                }

                try {
                    const res = await fetch('/admin/users/', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({session_id, full_name})
                    });

                    const data = await res.json();

                    if (res.ok) {
                        resultDiv.innerHTML = `<div class="success">Добавлен: ${data.full_name}<br>Сессия: ${data.session_id}</div>`;
                        document.getElementById('session_id').value = '';
                        document.getElementById('full_name').value = '';
                    } else {
                        resultDiv.innerHTML = `<div class="error">${data.detail || 'Ошибка'}</div>`;
                    }
                } catch (error) {
                    resultDiv.innerHTML = '<div class="error">Ошибка соединения</div>';
                }
            }

            async function findWorker() {
                const sessionId = document.getElementById('session_id_search').value;
                const resultDiv = document.getElementById('findResult');

                if (!sessionId) {
                    resultDiv.innerHTML = '<div class="error">Введите Session ID</div>';
                    return;
                }

                try {
                    const res = await fetch(`/admin/users/by-session/${sessionId}`);
                    if (res.status === 200) {
                        const data = await res.json();
                        resultDiv.innerHTML = `<div class="success">Найден: ${data.full_name}<br>Session: ${data.session_id}<br>ID в БД: ${data.id}</div>`;
                    } else {
                        resultDiv.innerHTML = '<div class="error">Пользователь не найден</div>';
                    }
                } catch (error) {
                    resultDiv.innerHTML = '<div class="error">Ошибка соединения</div>';
                }
            }

            async function deleteWorker() {
                const sessionId = document.getElementById('session_id_delete').value;
                const resultDiv = document.getElementById('deleteResult');

                if (!sessionId) {
                    resultDiv.innerHTML = '<div class="error">Введите Session ID</div>';
                    return;
                }

                if (!confirm(`Вы уверены, что хотите удалить пользователя с Session ID ${sessionId}?`)) {
                    return;
                }

                try {
                    const res = await fetch(`/admin/users/by-session/${sessionId}`, {
                        method: 'DELETE'
                    });

                    if (res.status === 204) {
                        resultDiv.innerHTML = '<div class="success">Пользователь успешно удалён</div>';
                        document.getElementById('session_id_delete').value = '';
                    } else {
                        const data = await res.json();
                        resultDiv.innerHTML = `<div class="error">${data.detail || 'Ошибка при удалении'}</div>`;
                    }
                } catch (error) {
                    resultDiv.innerHTML = '<div class="error">Ошибка соединения</div>';
                }
            }
        </script>
    </body>
    </html>
    """