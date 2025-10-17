from app.models.config_model import ConfigModel
from app.models.user import BaseUserIDToken
from app.models.org_admin import BaseOrgAdmin
from app.models.org_user import BaseOrgUser
from app.models.bkl_super_admin import BaseBKLSuperAdmin
from app.models.ln_admin import BaseLNAdmin
from app.models.org_supervisor import BaseOrgSupervisor
from typing import Optional, List
from datetime import datetime

class UserResponse(ConfigModel):
    user_id: int
    first_name: str
    last_name: str
    type: str
    email: str
    department_id: Optional[int] = None
    rank: Optional[int] = None
    id_username: Optional[str] = None
    flagged: Optional[bool] = None
    access_token: str

class OrgUserRoleResponse(ConfigModel):
    first_name: str
    last_name: str
    rank: int
    id_username: str
    org_user_role_id: int
class UserRoleAssignmentResponse(ConfigModel):
    users: List[OrgUserRoleResponse]
class UserRoleCountResponse(ConfigModel):
    roles: List

class OrganisationResponse(ConfigModel):
    message: Optional[str] = None
    organisation_id: int
    name: str
    popup_interval_seconds: int

class DepartmentResponse(ConfigModel):
    message: Optional[str] = None
    department_id: int
    department_name: str
    organisation_id: Optional[int] = None
    organisation_name: Optional[str] = None
class DepartmentsResponse(ConfigModel):
    organisation_id: int
    organisation_name: str
    departments: list[DepartmentResponse]

class ModuleResponse(ConfigModel):
    module_id: int
    module_name: str
    organisation_id: Optional[int] = None
    organisation_name: Optional[str] = None
class ModulesResponse(ConfigModel):
    organisation_id: int
    organisation_name: str
    modules: list[ModuleResponse]
class ModuleSectionCount(ConfigModel):  
    module_id: int
    module_name: str
    section_count: int
class ModuleSectionCountResponse(ConfigModel):
    modules: List[ModuleSectionCount]

class SuggestedSearchResponse(ConfigModel):
    suggested_search_id: int
    content: str
class SuggestedSearchesResponse(ConfigModel):
    organisation_id: int
    organisation_name: str
    suggested_searches: list[SuggestedSearchResponse]

class BaseRoleResponse(ConfigModel):
    id: int
    name: str
class UserRolesResponse(ConfigModel):
    roles: list[BaseRoleResponse]
    organisation_id: int
    organisation_name: str
class UserRoleCount(ConfigModel):
    role_id: int
    role_name: str
    users_count: int
class UserRoleCountResponse(ConfigModel):
    organisation_id: int
    organisation_name: str
    user_role_count: List[UserRoleCount]
class UserRoleModules(ConfigModel):
    role_id: int
    role_name: str
    modules_count: int
class UserRoleModulesResponse(ConfigModel):
    organisation_id: int
    organisation_name: str
    modules_count: List[UserRoleModules]
class OrgUsers(ConfigModel):
    id: int
    first_name: str
    last_name: str
    rank: int
    department_name: str
    id_username: str
    role: str
    progress: int
    role_id: int
    department_id: int
    is_flagged: bool
class OrgUsersResponse(ConfigModel):
    users: List[OrgUsers]
class OrgUserResponse(ConfigModel):
    first_name: str
    last_name: str
    role: str
    department_name: str
    start_date: datetime | None = None
    completed_date: datetime | None = None
    progress: int
    is_flagged: bool
class UsersPerRole(ConfigModel):
    last_name: str
    first_name: str
    department: str
    department_id: int
class UsersPerRoleResponse(ConfigModel):
    role_name: str
    users_count: int
    users: List[UsersPerRole]

class VideoResponse(ConfigModel):
    id: int
    link: str
    transcript: str
    captions_link: Optional[str] = None
    duration: int
    start_at: Optional[int] = None
    thumbnail_link: str

class StepResponse(ConfigModel):
    id: int
    name: str
    description: str
    step_number: int
    learning_id: int
    transcript: Optional[str] = None
    learning_module: Optional[str] = None
    learning_section: Optional[str] = None
    learning_section_id: Optional[int] = None
    learning_video_link: Optional[str] = None

class NextSectionResponse(ConfigModel):
    section_id: Optional[int] = None
    section_name: Optional[str] = None
    section_type: Optional[str] = None
    order: Optional[int] = None
    completed: Optional[bool] = None
    module_name: Optional[str] = None
    is_favorite: Optional[bool] = None
class SectionResponse(ConfigModel):
    section_id: int
    name: str
    description: str
    tags: str
    module_id: int
    type: str
    is_favorite: Optional[bool] = None
    module_name: Optional[str] = None
    views: Optional[int] = None
    status: Optional[bool] = None
    scenario_introduction: Optional[str] = None
    favorite: Optional[bool] = None
    progress: Optional[int] = None
    keytakeaways: Optional[list[str]] = None
    video: Optional[VideoResponse] = None
    steps: Optional[list[StepResponse]] = None

class SectionUpdateResponse(ConfigModel):
    section_id: int
    name: str
    description: Optional[str] = None
    tags: Optional[str] = None
    module_id: int
    type: str
    key_takeaways: Optional[list[str]] = []
    video_id: Optional[int] = None 
    scenario_introduction: Optional[str] = None
    scenario_steps: Optional[list[StepResponse]] = None 

class SectionSearchResponse(ConfigModel):
    section_id: int
    name: str
    description: str
    tags: str
    module_id: int
    module_name: str
    type: str
    is_complete: bool
    completed_on: Optional[datetime] = None
    button_label: Optional[bool] = None
    progress: int
    is_favorite: bool
    views: int
    transcript: Optional[str] = None

class SectionAnalyticResponse(ConfigModel):
    section_id: int
    section_name: str
    module_id: int
    module_name: str
    views: int
    type: str
    updated_at: datetime

class UserAssignmentResponse(ConfigModel):
    message: Optional[str] = None
    org_user_role_id: Optional[int] = None
    org_user_role_name: Optional[str] = None
    module_id: Optional[int] = None
    module_name: Optional[str] =None
    section_id: Optional[int] = None
    section_name: Optional[str] = None
class UserAssignmentsResponse(ConfigModel):
    message: Optional[str] = None
    org_user_role_id: int
    org_user_role_name: str
    user_modules: list[UserAssignmentResponse]
class UserSectionAssignment(ConfigModel):
    module_id: int
    module_name: str
    section_id: int
    section_name: str
    is_assigned: bool
class UserSectionAssignmentResponse(ConfigModel):
    modules: List[UserSectionAssignment]

class UserActivityLogResponse(ConfigModel):
    section_id: int
    section_name: str
    progress: int
    views: int
class UserActivityResponse(ConfigModel):
    users_name: str
    department: str
    role: str
    progress: int
class UserActivityLogsResponse(ConfigModel):
    logs: list[UserActivityResponse]
class UserActivityProgressResponse(ConfigModel):
    lastName: Optional[str] = None
    firstName: Optional[str] = None
    progress: int
    completed_date: Optional[datetime] = None
class UserActivityFrequentsResponse(ConfigModel):
    module_name: str
    section_name: str
    views: int
    section_id: int
    type: str
class UserActivityFrequentResponse(ConfigModel):
    user_id: int
    frequent: List[UserActivityFrequentsResponse]
class UserActivityHistoryResponse(ConfigModel):
    section_id: int
    section_type: str
    module_name: str
    section_name: str
    date: datetime
class UserActivityHistoriesResponse(ConfigModel):
    user_id: int
    history: List[UserActivityHistoryResponse]
class FeaturedSections(ConfigModel):
    module_id: int
    module_name: str
    section_id: int
    section_name: str
    type: str 
    section_type: str
class FeaturedSectionsResponse(ConfigModel):
    sections: List[FeaturedSections]
class UserSectionsActivity(ConfigModel):
    section_id: int
    section_name: str
    module_id: int
    module_name: str
    section_type: str
    progress: int
    views: int
class UserSectionsActivityResponse(ConfigModel):
    sections: List[UserSectionsActivity]

class InteractiveQuestionResponse(ConfigModel):
    message: Optional[str]  = None
    question: str
    answer1: str
    answer2: str
    answer3: str
    correct_answer: str
class InteractiveQuestionsResponse(ConfigModel):
    questions : list[InteractiveQuestionResponse]
class InteractiveQuestionAnswerResponse(ConfigModel):
    is_correct: bool

class UserFavoriteResponse(ConfigModel):
    section_id: int
    section_name: str
    module_id: int
    module_name: str
    type: Optional[str] = None
    is_favorite: Optional[bool] = None
class UserFavoritesResponse(ConfigModel):
    favorites: List[UserFavoriteResponse]


class SearchResponse(ConfigModel):
    results: list[SectionResponse]

class SearchLogResponse(ConfigModel):
    searches: int
    question: str

class SearchLogsResponse(ConfigModel):
    results: list[SearchLogResponse]

class SearchAnalyticResponse(ConfigModel):
    click_through: int
    module_name: str
    section_name: str
    section_id: int
    module_id: int
    type: Optional[str] = None

class SearchAnalyticsResponse(ConfigModel):
    results: list[SearchAnalyticResponse]

class SearchHistoryLogResponse(ConfigModel):
    last_updated: datetime
    question: str

class SearchHistoryLogsResponse(ConfigModel):
    user_id: int
    history: List[SearchHistoryLogResponse]

class CertificateResponse(ConfigModel):
    first_name: str
    last_name: str
    date: datetime