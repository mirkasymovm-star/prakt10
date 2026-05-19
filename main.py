from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from database import engine, get_db
import models
from schemas import *
from middleware import AuthMiddleware
from otp import send_otp, verify_otp
import auth

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Posts API by Богдан хуесос")

# Подключаем middleware
app.add_middleware(AuthMiddleware)

# ===================== AUTH =====================
@app.post("/auth/send-otp")
def send_otp_endpoint(request: SendOTPRequest, db: Session = Depends(get_db)):
    send_otp(db, request.email)
    return {"message": "OTP отправлен"}

@app.post("/auth/verify-otp", response_model=Token)
def verify_otp_endpoint(request: VerifyOTPRequest, db: Session = Depends(get_db)):
    user = verify_otp(db, request.email, request.otp)
    access = auth.create_access_token({"sub": user.email})
    refresh = auth.create_refresh_token({"sub": user.email})
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}

# ===================== POSTS CRUD =====================

@app.get("/posts", response_model=list[PostResponse])
def get_all_posts(db: Session = Depends(get_db), limit: int = 50, skip: int = 0):
    posts = db.query(models.Post).order_by(models.Post.created_at.desc()).offset(skip).limit(limit).all()
    return posts

@app.get("/posts/{post_id}", response_model=PostResponse)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(404, "Пост не найден")
    return post

@app.post("/posts", response_model=PostResponse)
def create_post(post: PostCreate, request: Request, db: Session = Depends(get_db)):
    user = request.state.current_user
    new_post = models.Post(
        title=post.title,
        content=post.content,
        owner_id=user.id
    )
    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return new_post

@app.put("/posts/{post_id}", response_model=PostResponse)
def update_post(post_id: int, post_data: PostUpdate, request: Request, db: Session = Depends(get_db)):
    user = request.state.current_user
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    
    if not post:
        raise HTTPException(404, "Пост не найден")
    
    if post.owner_id != user.id and not user.is_admin:
        raise HTTPException(403, "Это не твой пост, соси")

    if post_data.title:
        post.title = post_data.title
    if post_data.content:
        post.content = post_data.content

    db.commit()
    db.refresh(post)
    return post

@app.delete("/posts/{post_id}")
def delete_post(post_id: int, request: Request, db: Session = Depends(get_db)):
    user = request.state.current_user
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    
    if not post:
        raise HTTPException(404, "Пост не найден")
    
    if post.owner_id != user.id and not user.is_admin:
        raise HTTPException(403, "Это не твой пост, иди нахуй")

    db.delete(post)
    db.commit()
    return {"message": "Пост успешно удалён"}
