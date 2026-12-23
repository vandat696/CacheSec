"""Validate declared observations for the existing read-only shadow prototype.

This validator does not authenticate caller metadata or grant permission to run a tool.
"""

from agenticache.contracts import ReadOpportunity


class ReadOpportunityVerifier:
    def target(self, opportunity: ReadOpportunity) -> str | None:
        if len(opportunity.matches) != 1:
            return None
        path = opportunity.matches[0]
        if path not in opportunity.permitted or path in opportunity.observed:
            return None
        return path
