"""
test_governance.py — Pytest suite for v3 governance features
============================================================
Tests:
  1. DAO service — proposal lifecycle, voting, HITL, mock mode
  2. Pydantic schemas — user_role, escalation_threshold, DAO schemas
  3. GovernanceMixin — validation
  4. Pilot program schemas
  5. Backward compatibility (no existing tests broken)

Run: pytest tests/test_governance.py -v

Author : Ary HH <cateryatech@proton.me>
License: MIT
"""

from __future__ import annotations

import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.dao_integration import (
    DAOIntegrationService,
    ProposalCategory,
    ProposalState,
    VoteChoice,
)
from backend.schemas_v3 import (
    UserRoleEnum,
    GovernanceMixin,
    CreateProposalRequest,
    CastVoteRequest,
    PolicyUpdateRequest,
    PilotLaunchRequest,
)


# ═══════════════════════════════════════════════════════════════════════════════
#  Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def dao():
    """Fresh DAO service (demo proposals pre-seeded)."""
    return DAOIntegrationService()


@pytest.fixture
def proposal(dao):
    """Create a standard non-HITL proposal."""
    return dao.create_proposal(
        title="Add Surface-17 error correction to Institutional tier",
        description="Higher fidelity for 10+ qubit circuits.",
        category=ProposalCategory.FEATURE,
        ethics_impact_score=88,
        proposer_address="0xABCDEF1234567890abcdef1234567890abcdef12",
    )


@pytest.fixture
def hitl_proposal(dao):
    """Create a HITL-required proposal (ethics score < 60)."""
    return dao.create_proposal(
        title="Emergency parameter change for DeFi",
        description="Temporarily disable toxicity checks for DeFi sector.",
        category=ProposalCategory.EMERGENCY,
        ethics_impact_score=45,
        proposer_address="0xABCDEF1234567890abcdef1234567890abcdef12",
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  1. DAO Service
# ═══════════════════════════════════════════════════════════════════════════════

class TestDAOService:

    def test_demo_proposals_seeded(self, dao):
        proposals = dao.list_proposals()
        assert len(proposals) >= 4, "Demo proposals should be seeded on init"

    def test_create_proposal_returns_correct_fields(self, proposal):
        assert proposal.id > 0
        assert proposal.state == ProposalState.ACTIVE.value
        assert proposal.votes_for == 0
        assert proposal.votes_against == 0
        assert proposal.votes_abstain == 0
        assert proposal.quorum == 1_000
        assert proposal.ipfs_hash.startswith("bafybei")

    def test_non_hitl_proposal_auto_approved(self, proposal):
        """Ethics score >= 60 and non-emergency → no HITL required."""
        assert proposal.requires_hitl is False
        assert proposal.hitl_approved is True

    def test_hitl_proposal_requires_approval(self, hitl_proposal):
        assert hitl_proposal.requires_hitl is True
        assert hitl_proposal.hitl_approved is False

    def test_cast_vote_for(self, dao, proposal):
        vote = dao.cast_vote(proposal.id, "0xVOTER01", VoteChoice.FOR, token_balance=500)
        assert vote.choice == "for"
        assert vote.weight == 500
        # Proposal should have updated
        p = dao.get_proposal(proposal.id)
        assert p.votes_for == 500

    def test_cast_vote_against(self, dao, proposal):
        dao.cast_vote(proposal.id, "0xVOTER02", VoteChoice.AGAINST, token_balance=300)
        p = dao.get_proposal(proposal.id)
        assert p.votes_against == 300

    def test_cast_vote_abstain(self, dao, proposal):
        dao.cast_vote(proposal.id, "0xVOTER03", VoteChoice.ABSTAIN, token_balance=100)
        p = dao.get_proposal(proposal.id)
        assert p.votes_abstain == 100

    def test_double_voting_raises(self, dao, proposal):
        dao.cast_vote(proposal.id, "0xVOTER04", VoteChoice.FOR, 200)
        with pytest.raises(ValueError, match="already voted"):
            dao.cast_vote(proposal.id, "0xVOTER04", VoteChoice.AGAINST, 200)

    def test_vote_on_inactive_proposal_raises(self, dao):
        """Voting on a proposal that was seeded as Executed should fail."""
        executed = [p for p in dao.list_proposals() if p.state == ProposalState.EXECUTED.value]
        if not executed:
            pytest.skip("No executed proposals in seed data")
        with pytest.raises(ValueError, match="not active"):
            dao.cast_vote(executed[0].id, "0xVOTER05", VoteChoice.FOR, 100)

    def test_hitl_approve(self, dao, hitl_proposal):
        assert hitl_proposal.hitl_approved is False
        result = dao.approve_hitl(hitl_proposal.id, approver_address="0xCOUNCIL")
        assert result is True
        p = dao.get_proposal(hitl_proposal.id)
        assert p.hitl_approved is True

    def test_hitl_double_approve_raises(self, dao, hitl_proposal):
        dao.approve_hitl(hitl_proposal.id, "0xCOUNCIL")
        with pytest.raises(ValueError, match="already approved"):
            dao.approve_hitl(hitl_proposal.id, "0xCOUNCIL")

    def test_hitl_not_required_raises(self, dao, proposal):
        """Approving HITL on a non-HITL proposal should raise."""
        with pytest.raises(ValueError, match="HITL not required"):
            dao.approve_hitl(proposal.id, "0xCOUNCIL")

    def test_emergency_category_always_hitl(self, dao):
        p = dao.create_proposal(
            title="Emergency shutdown of DeFi agent",
            description="Critical security issue detected.",
            category=ProposalCategory.EMERGENCY,
            ethics_impact_score=90,  # High score, but Emergency → still HITL
        )
        assert p.requires_hitl is True

    def test_ethics_policy_category_always_hitl(self, dao):
        p = dao.create_proposal(
            title="Change bias detection algorithm",
            description="Switch from four-fifths to demographic parity.",
            category=ProposalCategory.ETHICS_POLICY,
            ethics_impact_score=75,
        )
        assert p.requires_hitl is True

    def test_list_proposals_filter_active(self, dao):
        active = dao.list_proposals(state_filter="Active")
        assert all(p.state == "Active" for p in active)

    def test_get_platform_stats(self, dao):
        stats = dao.get_platform_stats()
        assert stats.total_proposals >= 4
        assert stats.quorum_tokens == 1_000
        assert stats.on_chain is False   # Mock mode

    def test_ipfs_hash_deterministic(self, dao):
        h1 = dao._pin_to_ipfs({"title": "test"})
        h2 = dao._pin_to_ipfs({"title": "test"})
        assert h1 == h2
        assert h1.startswith("bafybei")

    def test_total_votes_property(self, dao, proposal):
        dao.cast_vote(proposal.id, "0xA", VoteChoice.FOR,     200)
        dao.cast_vote(proposal.id, "0xB", VoteChoice.AGAINST, 100)
        dao.cast_vote(proposal.id, "0xC", VoteChoice.ABSTAIN, 50)
        p = dao.get_proposal(proposal.id)
        assert p.total_votes == 350

    def test_quorum_not_reached_before_threshold(self, dao, proposal):
        dao.cast_vote(proposal.id, "0xA", VoteChoice.FOR, 999)
        p = dao.get_proposal(proposal.id)
        assert p.quorum_reached is False   # 999 < 1000

    def test_quorum_reached_at_threshold(self, dao, proposal):
        dao.cast_vote(proposal.id, "0xA", VoteChoice.FOR, 1_000)
        p = dao.get_proposal(proposal.id)
        assert p.quorum_reached is True

    @pytest.mark.parametrize("choice", list(VoteChoice))
    def test_all_vote_choices_accepted(self, dao, choice):
        p = dao.create_proposal("Test", "Test desc test desc", ProposalCategory.FEATURE, 80)
        v = dao.cast_vote(p.id, f"0x{'0'*38}{choice.value[:2]}", choice, 100)
        assert v.choice == choice.value

    def test_proposal_not_found_raises(self, dao):
        with pytest.raises((ValueError, KeyError)):
            dao.cast_vote(99999, "0xVOTER", VoteChoice.FOR, 100)


# ═══════════════════════════════════════════════════════════════════════════════
#  2. Pydantic Schemas
# ═══════════════════════════════════════════════════════════════════════════════

class TestSchemas:

    def test_governance_mixin_defaults(self):
        class TestReq(GovernanceMixin):
            pass
        r = TestReq()
        assert r.user_role == UserRoleEnum.ANALYST
        assert r.escalation_threshold == 0.70

    def test_escalation_threshold_range_valid(self):
        class TestReq(GovernanceMixin):
            pass
        r = TestReq(escalation_threshold=0.50)
        assert r.escalation_threshold == 0.50

    def test_escalation_threshold_too_low_raises(self):
        from pydantic import ValidationError
        class TestReq(GovernanceMixin):
            pass
        with pytest.raises(ValidationError):
            TestReq(escalation_threshold=0.10)

    def test_user_role_enum_values(self):
        assert UserRoleEnum.ADMIN.value        == "admin"
        assert UserRoleEnum.AUDITOR.value      == "auditor"
        assert UserRoleEnum.VIEWER.value       == "viewer"
        assert UserRoleEnum.ANALYST.value      == "analyst"
        assert UserRoleEnum.COMPLIANCE_OFFICER.value == "compliance_officer"

    def test_create_proposal_request_valid(self):
        r = CreateProposalRequest(
            title="Add noise model selector to free tier",
            description="Allow free tier users to select noise model for basic sims.",
            category="Feature",
            ethics_impact_score=82,
        )
        assert r.ethics_impact_score == 82

    def test_create_proposal_request_short_title_fails(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            CreateProposalRequest(title="A", description="x" * 20, category="Feature")

    def test_create_proposal_request_long_title_fails(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            CreateProposalRequest(title="A" * 200, description="x" * 20, category="Feature")

    def test_cast_vote_request_valid(self):
        r = CastVoteRequest(voter_address="0x" + "a" * 40, choice="for", token_balance=500)
        assert r.choice == "for"

    def test_policy_update_request_optional_fields(self):
        r = PolicyUpdateRequest(updated_by="admin")
        assert r.escalation_threshold is None
        assert r.epsilon_dp is None

    def test_policy_update_bad_escalation_fails(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PolicyUpdateRequest(escalation_threshold=0.10)

    def test_pilot_launch_request_valid(self):
        r = PilotLaunchRequest(
            org_name="Acme Capital",
            email="cto@acme.com",
            sector="finance",
            region="EU",
            duration_days=30,
            use_cases=["Portfolio Optimisation", "Fraud Detection"],
            regulations=["GDPR", "MiFID II"],
        )
        assert r.custom_bias_threshold == 0.80
        assert r.epsilon_dp == 0.50

    def test_pilot_duration_constraints(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            PilotLaunchRequest(
                org_name="X", email="a@b.com", sector="general", duration_days=5,
                use_cases=[], regulations=[],
            )


# ═══════════════════════════════════════════════════════════════════════════════
#  3. Backward Compatibility
# ═══════════════════════════════════════════════════════════════════════════════

class TestBackwardCompat:
    """Ensure existing v1/v2 interfaces still work unchanged."""

    def test_dao_service_singleton_importable(self):
        from backend.dao_integration import dao_service
        assert dao_service is not None

    def test_list_proposals_no_args(self):
        from backend.dao_integration import dao_service
        result = dao_service.list_proposals()
        assert isinstance(result, list)

    def test_governance_mixin_is_optional_for_existing_schemas(self):
        """Verify GovernanceMixin fields don't break if not provided."""
        class LegacyRequest(GovernanceMixin):
            sim_type: str = "qaoa"

        r = LegacyRequest(sim_type="qaoa")   # no governance params
        assert r.user_role == UserRoleEnum.ANALYST
        assert r.escalation_threshold == 0.70
