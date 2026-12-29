"""Temporal workflow for the Shoplytics logout token revocation process."""

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    import activities

TASK_QUEUE = "shoplytics-auth"

ACTIVITY_TIMEOUT = timedelta(seconds=30)
ACTIVITY_RETRY_POLICY = RetryPolicy(maximum_attempts=5)


@workflow.defn
class LogoutRevocationWorkflow:
    """Make a logged-out token stop working immediately.

    Input carries only the token id (jti) and its expiry from the JWT
    payload, never the token itself.
    """

    @workflow.run
    async def run(self, request: activities.RevocationRequest) -> dict:
        already_revoked = await workflow.execute_activity(
            activities.check_token_revoked,
            request.jti,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
        )
        if already_revoked:
            return {"already_revoked": True, "revoked": True}

        revoked = await workflow.execute_activity(
            activities.revoke_token,
            request,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
        )
        return {"already_revoked": False, "revoked": revoked}
