"""FairNotice rule catalog by jurisdiction and life event."""

from .first_hire import texas_first_hire_ruleset
from .florida_first_hire import florida_first_hire_ruleset
from .florida_job_loss import florida_job_loss_ruleset
from .job_loss import ohio_job_loss_ruleset
from .ohio_first_hire import ohio_first_hire_ruleset

__all__ = [
    "ohio_job_loss_ruleset",
    "texas_first_hire_ruleset",
    "florida_job_loss_ruleset",
    "ohio_first_hire_ruleset",
    "florida_first_hire_ruleset",
]
