from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.db import get_session
from app.models import User
from app.schemas import UserCreate, UserRead, Token
from app.security import get_password_hash, verify_password, create_access_token

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")


@router.post('/register', response_model=UserRead)
async def register(user_in: UserCreate, session: AsyncSession = Depends(get_session)):
    q = select(User).where(User.email == user_in.email)
    result = await session.exec(q)
    existing = result.scalars().first()
    if existing:
        raise HTTPException(status_code=400, detail='Email already registered')

    user = User(email=user_in.email, hashed_password=get_password_hash(user_in.password))
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@router.post('/token', response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_session)
):
    q = select(User).where(User.email == form_data.username)
    result = await session.exec(q)
    user = result.scalars().first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect email or password',
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(subject=str(user.id))
    return {"access_token": token, "token_type": "bearer"}


async def get_current_user(token: str = Depends(oauth2_scheme), session: AsyncSession = Depends(get_session)) -> User:
    from jose import jwt, JWTError
    from app.core.config import settings
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = int(payload.get('sub'))
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')

    q = select(User).where(User.id == user_id)
    result = await session.exec(q)
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=401, detail='User not found')

    return user


@router.get('/me', response_model=UserRead)
async def read_me(current_user: User = Depends(get_current_user)):
    return current_user
