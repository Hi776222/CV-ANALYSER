"""Client HTTP à connecter à l'API Django REST Framework."""

class APIClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def health_check(self):
        # À implémenter lorsque l'endpoint health de l'API sera créé.
        raise NotImplementedError("Endpoint API non configuré.")
