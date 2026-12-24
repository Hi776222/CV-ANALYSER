from rest_framework.permissions import BasePermission


class IsCandidateOrAdministrator(BasePermission):
    """
    Autorise les candidats sur leurs propres ressources
    et les administrateurs sur les endpoints prot?g?s.
    Les utilisateurs historiques sans groupe sont candidats par d?faut.
    """

    message = "Votre r?le ne permet pas d'acc?der ? cette ressource."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        roles = set(user.groups.values_list("name", flat=True))

        if not roles:
            roles = {"candidate"}

        return bool(roles.intersection({"candidate", "administrator"}))
