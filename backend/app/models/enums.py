from enum import StrEnum


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    ERROR = "error"


class TaskType(StrEnum):
    API_TEST = "api_test"
    UNIT_TEST = "unit_test"
    INTEGRATION_TEST = "integration_test"
