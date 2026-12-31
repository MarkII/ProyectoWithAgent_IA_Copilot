from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from apps.accounts.models import User, UserType


@receiver(m2m_changed, sender=User.groups.through)
def prevent_external_group_assignment(
    sender,
    instance,
    action,
    pk_set,
    **kwargs,
):
    if (
        action != 'pre_add'
        or not pk_set
        or instance.user_type != UserType.EXTERNAL
    ):
        return

    raise ValidationError('External users cannot join groups.')


@receiver(m2m_changed, sender=User.user_permissions.through)
def prevent_external_direct_permissions(
    sender,
    instance,
    action,
    pk_set,
    **kwargs,
):
    if (
        action == 'pre_add'
        and pk_set
        and instance.user_type == UserType.EXTERNAL
    ):
        raise ValidationError('External users cannot receive direct permissions.')
