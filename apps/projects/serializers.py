from rest_framework import serializers

from apps.projects.models import Project


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = (
            'id',
            'name',
            'description',
            'customer',
            'status',
            'is_archived',
        )
        read_only_fields = ('id', 'status', 'is_archived')

    def validate(self, attrs):
        forbidden_fields = {'status', 'is_archived'}.intersection(
            self.initial_data
        )
        if forbidden_fields:
            raise serializers.ValidationError(
                {
                    field: 'This field can only be changed through its action.'
                    for field in sorted(forbidden_fields)
                }
            )
        return attrs
