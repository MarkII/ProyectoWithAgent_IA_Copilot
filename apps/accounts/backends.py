from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import ObjectDoesNotExist

from apps.accounts.models import UserType


class CustomerLinkedModelBackend(ModelBackend):
    def user_can_authenticate(self, user):
        if not super().user_can_authenticate(user):
            return False
        if user.user_type != UserType.EXTERNAL:
            return True

        try:
            user.customer_contact
        except ObjectDoesNotExist:
            return False
        return True
