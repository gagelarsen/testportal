from django.contrib.auth.models import User
from rest_framework import serializers
from testportal.models import TestResult


class TestResultSerializer(serializers.ModelSerializer):
    # Optional so callers can omit it: a new result is credited to the caller,
    # and an update that leaves it out keeps the existing user.
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)

    class Meta:
        model = TestResult
        fields = ('id', 'result', 'test_case', 'result_date', 'user', 'note', 'duration', 'bug_id')

    def create(self, validated_data):
        validated_data.setdefault('user', self.context['request'].user)
        return super().create(validated_data)
