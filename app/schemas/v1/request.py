from typing import List, Optional
from app.models.config_model import ConfigModel
from pydantic.networks import EmailStr
from datetime import datetime
import json

class LoginRequest(ConfigModel):
    email: EmailStr

class CertificateRequest(ConfigModel):
    firstName: str
    lastName: str

class OrganisationUpdateRequest(ConfigModel):
    name: Optional[str] = None
    popup_interval_seconds: Optional[int] = None
class OrganisationRequest(ConfigModel):
    name: str
    popup_interval_seconds: int
    
class DepartmentUpdateRequest(ConfigModel):
    name: Optional[str] = None
    organisation_id: Optional[int] = None
class DepartmentRequest(ConfigModel):
    name: str
    organisation_id: int

class ModuleUpdateRequest(ConfigModel):
    name: Optional[str] = None
    organisation_id: Optional[int] = None
class ModuleRequest(ConfigModel):
    name: str
    organisation_id: int

class UserRoleAssignmentRequest(ConfigModel):
    user_ids: List[int]
    role_id: int

class SuggestedSearchRequest(ConfigModel):
    content: List[str]
    organisation_id: int

class ScenarioStep(ConfigModel):
    step_number: int
    learning_id: int
    description: str
    name: str

class ScenarioUpdateStep(ConfigModel):
    step_number: Optional[int] = None
    learning_id: Optional[int] = None
    description: Optional[str] = None
    name: Optional[str] = None
class SectionUpdateRequest(ConfigModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None
    module_id: Optional[int] = None
    key_takeaways: Optional[list[str]] = None
    video_id: Optional[int] = None
    scenario_introduction: Optional[str] = None
    scenario_steps: Optional[list[ScenarioUpdateStep]] = None

class SectionRequest(ConfigModel):
    name: str
    description: str
    tags: str
    module_id: int
    video_id: Optional[int] = None
    type: str
    scenario_introduction: str | None = None
    scenario_steps: list[ScenarioStep] | None = None
    key_takeaways: list[str] | None = None


class UserAssignmentRequest(ConfigModel):
    org_user_role_id: int
    module_id: int
    section_id: int

class UserActivityLogRequest(ConfigModel):
    section_id: int
    video_id: Optional[int] = None
    completed_duration: Optional[int] = None
    page: Optional[int] = None
class UserActivityLogsRequest(ConfigModel):
    flagged: bool
    department_id: Optional[int] = None
    role_id: Optional[int] = None
    users_name: Optional[str] = None
class UserActivityFrequentRequest(ConfigModel):
    user_id: int
    type: str

class InteractiveQuestionRequest(ConfigModel):
    question: str
    answer1: str
    answer2: str
    answer3: str
    correct_answer: str
class InteractiveQuestionUpdateRequest(ConfigModel):
    question: Optional[str] = None
    answer1: Optional[str] = None
    answer2: Optional[str] = None
    answer3: Optional[str] = None
    correct_answer: Optional[str] = None

