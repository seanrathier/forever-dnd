"""Authentication scaffolding for player accounts.

This is a minimal auth implementation for v1. For production,
consider integrating OAuth2 providers or a proper auth library.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import BaseModel, Field


class Player(BaseModel):
    """A registered player account."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    username: str
    display_name: str = ""
    password_hash: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    active_session_ids: list[str] = Field(default_factory=list)


class AuthToken(BaseModel):
    """An authentication token."""

    token: str
    player_id: str
    expires_at: datetime


class AuthManager:
    """Simple in-memory authentication manager."""

    def __init__(self, secret_key: str | None = None) -> None:
        self._secret = secret_key or os.getenv("SECRET_KEY", "dev-secret-key")
        self._players: dict[str, Player] = {}  # id -> Player
        self._usernames: dict[str, str] = {}  # username -> player_id
        self._tokens: dict[str, AuthToken] = {}  # token -> AuthToken

    def register(self, username: str, password: str, display_name: str = "") -> Player:
        """Register a new player."""
        if username in self._usernames:
            raise ValueError(f"Username '{username}' is already taken")

        password_hash = self._hash_password(password)
        player = Player(
            username=username,
            display_name=display_name or username,
            password_hash=password_hash,
        )

        self._players[player.id] = player
        self._usernames[username] = player.id
        return player

    def login(self, username: str, password: str) -> AuthToken:
        """Authenticate a player and return a token."""
        player_id = self._usernames.get(username)
        if not player_id:
            raise ValueError("Invalid username or password")

        player = self._players[player_id]
        if not self._verify_password(password, player.password_hash):
            raise ValueError("Invalid username or password")

        token = AuthToken(
            token=secrets.token_urlsafe(32),
            player_id=player_id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        )
        self._tokens[token.token] = token
        return token

    def validate_token(self, token_str: str) -> Player | None:
        """Validate a token and return the associated player."""
        token = self._tokens.get(token_str)
        if not token:
            return None
        if datetime.now(timezone.utc) > token.expires_at:
            del self._tokens[token_str]
            return None
        return self._players.get(token.player_id)

    def get_player(self, player_id: str) -> Player | None:
        return self._players.get(player_id)

    def _hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            (salt + self._secret).encode(),
            100000,
        )
        return f"{salt}:{hashed.hex()}"

    def _verify_password(self, password: str, password_hash: str) -> bool:
        try:
            salt, stored_hash = password_hash.split(":")
            computed = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode(),
                (salt + self._secret).encode(),
                100000,
            )
            return computed.hex() == stored_hash
        except (ValueError, AttributeError):
            return False
