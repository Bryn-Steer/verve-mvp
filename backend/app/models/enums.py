import enum


class UserRole(str, enum.Enum):
    INSTRUCTOR = "instructor"
    SCHOOL_ADMIN = "school_admin"
    VERVE_ADMIN = "verve_admin"


class ConsentStatus(str, enum.Enum):
    PENDING = "pending"
    GRANTED = "granted"
    REVOKED = "revoked"


class ConsentRecordStatus(str, enum.Enum):
    GRANTED = "granted"
    REVOKED = "revoked"


class ConsentMethod(str, enum.Enum):
    IN_APP = "in_app"
    PAPER_LOGGED = "paper_logged"


class SessionStatus(str, enum.Enum):
    CREATED = "created"
    RECORDING = "recording"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETE = "complete"
    FAILED = "failed"


class UploadStatus(str, enum.Enum):
    PENDING = "pending"
    PARTIAL = "partial"
    COMPLETE = "complete"
    FAILED = "failed"


class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class MediaFileType(str, enum.Enum):
    ROAD_VIDEO = "road_video"
    CABIN_VIDEO = "cabin_video"
    TELEMETRY_JSON = "telemetry_json"


class MediaFileUploadStatus(str, enum.Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    COMPLETE = "complete"
    FAILED = "failed"


class AnalysisJobStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
