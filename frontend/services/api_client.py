
import os

import requests
import streamlit as st


class APIClient:
    """Client centralisé pour communiquer avec le backend Django REST."""

    def __init__(self, base_url=None, timeout=300):
        self.base_url = (
            base_url or os.getenv("DJANGO_API_URL", "http://127.0.0.1:8000")
        ).rstrip("/")
        self.timeout = timeout

    def _headers(self):
        access = st.session_state.get("access_token")
        headers = {"Accept": "application/json"}
        if access:
            headers["Authorization"] = f"Bearer {access}"
        return headers

    def _refresh_access_token(self):
        refresh = st.session_state.get("refresh_token")
        if not refresh:
            return False

        try:
            response = requests.post(
                f"{self.base_url}/api/v1/auth/token/refresh/",
                json={"refresh": refresh},
                timeout=self.timeout,
            )
            if response.status_code != 200:
                self.logout()
                return False

            st.session_state["access_token"] = response.json()["access"]
            return True
        except requests.RequestException:
            return False

    def _request(self, method, endpoint, **kwargs):
        url = f"{self.base_url}{endpoint}"
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self._headers())

        response = requests.request(method, url, **kwargs)

        if response.status_code == 401 and self._refresh_access_token():
            kwargs["headers"] = self._headers()
            response = requests.request(method, url, **kwargs)

        if not response.ok:
            try:
                error = response.json()
            except ValueError:
                error = response.text
            raise APIError(f"Erreur API ({response.status_code}): {error}")

        if response.status_code == 204:
            return {}

        try:
            return response.json()
        except ValueError:
            return {"message": response.text}

    # AUTHENTIFICATION

    def register(
        self, username, email, password, password_confirm,
        first_name="", last_name=""
    ):
        return self._request(
            "POST",
            "/api/v1/auth/register/",
            headers={"Accept": "application/json"},
            json={
                "username": username,
                "email": email,
                "password": password,
                "password_confirm": password_confirm,
                "first_name": first_name,
                "last_name": last_name,
            },
        )

    def login(self, username, password):
        data = self._request(
            "POST",
            "/api/v1/auth/token/",
            headers={"Accept": "application/json"},
            json={"username": username, "password": password},
        )
        st.session_state["access_token"] = data["access"]
        st.session_state["refresh_token"] = data["refresh"]
        return self.me()

    def me(self):
        return self._request("GET", "/api/v1/auth/me/")

    def logout(self):
        for key in (
            "access_token", "refresh_token", "current_user", "cv_id",
            "selected_cv", "cv_analysis", "recommendations",
        ):
            st.session_state.pop(key, None)

    def is_authenticated(self):
        return bool(st.session_state.get("access_token"))

    # CV

    def get_cvs(self):
        return self._request("GET", "/api/v1/cvs/")

    def upload_cv(self, uploaded_file):
        headers = self._headers()
        headers.pop("Content-Type", None)
        return self._request(
            "POST",
            "/api/v1/cvs/",
            headers=headers,
            files={
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    uploaded_file.type or "application/octet-stream",
                )
            },
        )

    def get_cv(self, cv_id):
        return self._request("GET", f"/api/v1/cvs/{cv_id}/")

    # MATCHING - STREAMING UNIQUEMENT POUR LES RECOMMANDATIONS

    def generate_streaming_recommendations(
        self,
        cv_id,
        country=None,
        top_n=10,
        candidate_location=None,
        contract_type=None,
        search=None,
    ):
        payload = {
            "cv_id": cv_id,
            "top_n": top_n,
        }

        if country:
            payload["country"] = country
        if candidate_location:
            payload["candidate_location"] = candidate_location
        if contract_type:
            payload["contract_type"] = contract_type
        if search:
            payload["search"] = search

        return self._request(
            "POST",
            "/api/v1/matching/streaming-recommend/",
            json=payload,
        )

    def get_matching_results(self, cv_id=None):
        params = {"cv": cv_id} if cv_id else None
        return self._request("GET", "/api/v1/matching/", params=params)

    # BATCH - indépendant du Streaming

    def generate_recommendations(self, cv_id):
        return self._request(
            "POST",
            "/api/v1/matching/recommend/",
            json={"cv_id": cv_id},
        )

    def generate_advisor(self, cv_id, job_id, consent=False):
        return self._request(
            "POST",
            "/api/v1/matching/advisor/",
            json={
                "cv_id": cv_id,
                "job_id": job_id,
                "consent": consent,
            },
        )

    # OFFRES D'EMPLOI

    def get_jobs(
        self, search=None, country=None, offer_type=None,
        category=None, ordering=None
    ):
        params = {}
        if search:
            params["search"] = search
        if country:
            params["country"] = country
        if offer_type:
            params["offer_type"] = offer_type
        if category:
            params["category"] = category
        if ordering:
            params["ordering"] = ordering

        return self._request(
            "GET", "/api/v1/jobs/", params=params or None
        )

    # CANDIDATURES

    def get_applications(self):
        return self._request("GET", "/api/v1/applications/")

    def create_application(self, job_id, cv_id=None, notes=""):
        payload = {"job": job_id, "notes": notes}
        if cv_id:
            payload["cv"] = cv_id
        return self._request(
            "POST", "/api/v1/applications/", json=payload
        )

    def get_application(self, application_id):
        return self._request(
            "GET", f"/api/v1/applications/{application_id}/"
        )

    def update_application(self, application_id, notes):
        return self._request(
            "PATCH",
            f"/api/v1/applications/{application_id}/",
            json={"notes": notes},
        )


class APIError(Exception):
    """Erreur retournée par l'API Django REST."""
    pass
