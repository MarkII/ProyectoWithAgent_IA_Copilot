from rest_framework import serializers

from apps.customers.models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ('id', 'name', 'email', 'phone', 'is_archived')
        read_only_fields = ('id', 'is_archived')

    def validate(self, attrs):
        if 'is_archived' in self.initial_data:
            raise serializers.ValidationError(
                {
                    'is_archived': (
                        'This field can only be changed through the archive '
                        'action.'
                    )
                }
            )
        return attrs
