from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.responses import JSONResponse

from utils.simple_auth import (
    clear_session_cookie,
    create_session_token,
    find_auth_user_by_name,
    get_auth_status,
    get_session_token_from_request,
    set_session_cookie,
)

API_V1_AUTH_ROUTER = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


class AuthNameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)


@API_V1_AUTH_ROUTER.get("/status")
async def get_status(request: Request):
    token = get_session_token_from_request(request)
    return get_auth_status(token)


@API_V1_AUTH_ROUTER.get("/verify")
async def verify_session(request: Request):
    auth_status = get_auth_status(get_session_token_from_request(request))
    if not auth_status["configured"] or not auth_status["authenticated"]:
        raise HTTPException(status_code=401, detail="Unauthorized")

    return {
        "authenticated": True,
        "username": auth_status.get("username"),
    }


@API_V1_AUTH_ROUTER.post("/setup")
async def setup_user(body: AuthNameRequest, request: Request):
    return _create_authenticated_response(body.name, request)


@API_V1_AUTH_ROUTER.post("/login")
async def login(body: AuthNameRequest, request: Request):
    return _create_authenticated_response(body.name, request)


def _create_authenticated_response(name: str, request: Request):
    username = find_auth_user_by_name(name)
    if not username:
        raise HTTPException(status_code=400, detail="Name is required")

    token = create_session_token(username)
    response = JSONResponse(
        {"configured": True, "authenticated": True, "username": username}
    )
    set_session_cookie(response, token, request)
    return response


@API_V1_AUTH_ROUTER.post("/logout")
async def logout(request: Request):
    response = JSONResponse({"success": True})
    clear_session_cookie(response, request)
    return response
