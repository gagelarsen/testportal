from django.contrib.auth.models import User
from rest_framework import serializers
from testportal.models import TestResult


class TestResultSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)

    class Meta:
        model = TestResult
        fields = ('id', 'result', 'test_case', 'result_date', 'user', 'note', 'duration', 'bug_id')

    def create(self, validated_data):
        validated_data.setdefault('user', self.context['request'].user)
        return super().create(validated_data)
