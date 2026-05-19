from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import auth
from database import SessionLocal
from models import User

class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Пропускаем публичные роуты
        if request.url.path in ["/auth/send-otp", "/auth/verify-otp", "/docs", "/redoc", "/openapi.json"] or request.url.path.startswith("/posts") and request.method == "GET":
            return await call_next(request)

        # Проверяем токен
        token = request.headers.get("Authorization")
        if not token or not token.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Токен не найден, петух")

        token = token.split(" ")[1]
        try:
            payload = auth.decode_token(token)
            email = payload.get("sub")
            
            db = SessionLocal()
            user = db.query(User).filter(User.email == email).first()
            db.close()

            if not user or not user.is_active:
                raise HTTPException(status_code=401, detail="Пользователь не активирован")

            request.state.current_user = user
        except:
            raise HTTPException(status_code=401, detail="Недействительный токен")

        return await call_next(request)
