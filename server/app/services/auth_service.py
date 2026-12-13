
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.security import hash_password, verify_password, create_access_token
from app.schemas.user import UserRegisterRequest, UserLoginRequest, UserResponse, TokenResponse


class AuthService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.users = db["users"]

    async def register_user(self, payload: UserRegisterRequest) -> UserResponse:
        existing = await self.users.find_one({"email": payload.email.lower()})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already registered.",
            )

        user_doc = {
            "name": payload.name.strip(),
            "email": payload.email.lower(),
            "hashed_password": hash_password(payload.password),
            "role": payload.role,
        }
        result = await self.users.insert_one(user_doc)

        return UserResponse(
            id=str(result.inserted_id),
            name=user_doc["name"],
            email=user_doc["email"],
            role=user_doc["role"],
        )

    async def authenticate_user(self, payload: UserLoginRequest) -> TokenResponse:
        user_doc = await self.users.find_one({"email": payload.email.lower()})
        if not user_doc or not verify_password(payload.password, user_doc["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        user_id = str(user_doc["_id"])
        token = create_access_token(subject=user_id, role=user_doc["role"])

        return TokenResponse(
            access_token=token,
            user=UserResponse(
                id=user_id,
                name=user_doc["name"],
                email=user_doc["email"],
                role=user_doc["role"],
            ),
        )
