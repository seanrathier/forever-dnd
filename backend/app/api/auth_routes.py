"""Authentication API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

auth_router = APIRouter(tags=["auth"])


class RegisterRequest(BaseModel):
    username: str
    password: str
    display_name: str = ""


class LoginRequest(BaseModel):
    username: str
    password: str


class AuthResponse(BaseModel):
    token: str
    player_id: str
    username: str
    display_name: str


def _get_auth_manager():
    from app.main import auth_manager
    return auth_manager


@auth_router.post("/register", response_model=AuthResponse)
async def register(req: RegisterRequest) -> dict:
    """Register a new player account."""
    auth = _get_auth_manager()
    try:
        player = auth.register(
            username=req.username,
            password=req.password,
            display_name=req.display_name,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

    token = auth.login(req.username, req.password)
    return {
        "token": token.token,
        "player_id": player.id,
        "username": player.username,
        "display_name": player.display_name,
    }


@auth_router.post("/login", response_model=AuthResponse)
async def login(req: LoginRequest) -> dict:
    """Log in and receive an auth token."""
    auth = _get_auth_manager()
    try:
        token = auth.login(req.username, req.password)
    except ValueError:
        raise HTTPException(401, "Invalid username or password")

    player = auth.get_player(token.player_id)
    if not player:
        raise HTTPException(500, "Player not found after login")

    return {
        "token": token.token,
        "player_id": player.id,
        "username": player.username,
        "display_name": player.display_name,
    }


@auth_router.get("/me")
async def get_current_player(token: str) -> dict:
    """Get the current player's info from their token."""
    auth = _get_auth_manager()
    player = auth.validate_token(token)
    if not player:
        raise HTTPException(401, "Invalid or expired token")
    return {
        "player_id": player.id,
        "username": player.username,
        "display_name": player.display_name,
        "active_sessions": player.active_session_ids,
    }
