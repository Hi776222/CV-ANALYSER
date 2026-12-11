
import requests
import streamlit as st


class APIClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url.rstrip("/")
        self.token = st.session_state.get("access_token")

    def _headers(self, extra_headers=None):
        headers = dict(extra_headers or {})
        token = st.session_state.get("access_token") or self.token

        if token:
            headers["Authorization"] = f"Bearer {token}"

        return headers

    def _clear_tokens(self):
        st.session_state.pop("access_token", None)
        st.session_state.pop("refresh_token", None)
        self.token = None

    def _refresh_access_token(self):
        refresh_token = st.session_state.get("refresh_token")

        if not refresh_token:
            self._clear_tokens()
            return False

        url = f"{self.base_url}/api/v1/auth/token/refresh/"

        response = requests.post(
            url,
            json={"refresh": refresh_token},
            timeout=30,
        )

        if response.status_code in (400, 401):
            self._clear_tokens()
            return False

        response.raise_for_status()
        data = response.json()

        new_access = data.get("access")

        if not new_access:
            self._clear_tokens()
            return False

        self.token = new_access
        st.session_state["access_token"] = new_access

        if data.get("refresh"):
            st.session_state["refresh_token"] = data["refresh"]

        return True

    def _request(self, method, endpoint, **kwargs):
        url = f"{self.base_url}{endpoint}"

        timeout = kwargs.pop("timeout", 30)
        headers = self._headers(kwargs.pop("headers", None))

        response = requests.request(
            method,
            url,
            headers=headers,
            timeout=timeout,
            **kwargs,
        )

        if response.status_code == 401:
            if self._refresh_access_token():
                headers = self._headers()

                response = requests.request(
                    method,
                    url,
                    headers=headers,
                    timeout=timeout,
                    **kwargs,
                )
            else:
                raise requests.HTTPError(
                    "Session expirée. Veuillez vous reconnecter.",
                    response=response,
                )

        response.raise_for_status()
        return response

    def login(self, username: str, password: str):
        url = f"{self.base_url}/api/v1/auth/token/"

        response = requests.post(
            url,
            json={
                "username": username,
                "password": password,
            },
            timeout=30,
        )

        response.raise_for_status()
        data = response.json()

        self.token = data.get("access")

        st.session_state["access_token"] = self.token
        st.session_state["refresh_token"] = data.get("refresh")

        return data

    def upload_cv(self, uploaded_file):
        files = {
            "file": (
                uploaded_file.name,
                uploaded_file.getvalue(),
                uploaded_file.type or "application/octet-stream",
            )
        }

        response = self._request(
            "POST",
            "/api/v1/cvs/",
            files=files,
            timeout=180,
        )

        return response.json()

    def generate_recommendations(
        self,
        cv_id: int,
        country: str = "Morocco",
        top_n: int = 10,
    ):
        response = self._request(
            "POST",
            "/api/v1/matching/recommend/",
            json={
                "cv_id": cv_id,
                "country": country,
                "top_n": top_n,
            },
            timeout=180,
        )

        return response.json()

    def generate_advisor(
        self,
        cv_id: int,
        job_id: int,
        language: str = "French",
        consent_to_external_ai: bool = False,
    ):
        response = self._request(
            "POST",
            "/api/v1/matching/advisor/",
            json={
                "cv_id": cv_id,
                "job_id": job_id,
                "language": language,
                "consent_to_external_ai": consent_to_external_ai,
            },
            timeout=120,
        )

        return response.json()
