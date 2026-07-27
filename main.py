from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

import models, schemas, auth
from database import engine, get_db
from email_utils import send_verification_email, send_reset_password_email

models.Base.metadata.create_all(bind=engine)
app = FastAPI()

@app.post("/register", response_model=schemas.UserOut)
async def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(
        (models.User.username == user.username) | (models.User.email == user.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username Or Email has been used")

    new_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=auth.hash_password(user.password),
        is_verified=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = auth.create_verification_token(user.email)
    await send_verification_email(user.email, token)
    return new_user

@app.get("/verify-email")
def verify_email(token: str, db: Session = Depends(get_db)):
    email = auth.decode_verification_token(token)
    if email is None:
        raise HTTPException(status_code=400, detail="link expired")

    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise HTTPException(status_code=404, detail="no user")

    user.is_verified = True
    db.commit()
    return {"message": "authorize success"}

@app.post("/login")
def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()

    if db_user is None:
        raise HTTPException(status_code=401, detail="Username or Password incorrect")
    if not auth.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Username or Password incorrect")
    if not db_user.is_verified:
        raise HTTPException(status_code=403, detail="please confirm your email before continue")
    return {"message": "login success", "username": db_user.username, "email": db_user.email}

@app.post("/forgot-password")
async def forgot_password(request: schemas.ForgotPasswordRequest, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == request.email).first()
    if db_user:
        token = auth.create_reset_password_token(request.email)
        await send_reset_password_email(request.email, token)
    return {"message": "Set link to email"}

@app.post("/reset-password")
def reset_password(request: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    email = auth.decode_reset_password_token(request.token)
    if email is None:
        raise HTTPException(status_code=400, detail="link expired")

    db_user = db.query(models.User).filter(models.User.email == email).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="can't found this user")

    db_user.hashed_password = auth.hash_password(request.new_password)
    db.commit()
    return {"message": "success"}