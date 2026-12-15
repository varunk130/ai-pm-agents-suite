"""
Tests for all 6 pipeline agents — output validation, schema compliance,
context accumulation, and error handling.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

import itertools

import pytest

from pipeline.agents.base import SUMMARY_MAX_CHARS, UpstreamMissingError
from pipeline.agents.chief_of_staff import ChiefOfStaffAgent
from pipeline.agents.data_scientist import METRIC_LABELS, DataScientistAgent
from pipeline.agents.feedback_pipeline import FeedbackPipelineAgent
from pipeline.agents.metrics_narrator import MetricsNarratorAgent
from pipeline.agents.prd_architect import PRDArchitectAgent
from pipeline.agents.stakeholder_translator import (
    WORKSTREAMS,
    StakeholderTranslatorAgent,
    _workstream,
)
from pipeline.data.metrics_data import compute_trend_analysis
from pipeline.models import (
    Agent1Output,
    Agent2Output,
    Agent3Output,
    Agent4Output,
    Agent5Output,
    Agent6Output,
)


class TestFeedbackPipelineAgent:
    def test_produces_valid_output(self):
        agent = FeedbackPipelineAgent()
        output = agent.run({})
        assert isinstance(output, Agent1Output)

    def test_output_has_themes(self, agent1_output):
        assert len(agent1_output.themes) > 0

    def test_all_50_tickets_analyzed(self, agent1_output):
        assert agent1_output.total_tickets_analyzed == 50

    def test_severity_distribution_sums(self, agent1_output):
        total = sum(agent1_output.severity_distribution.values())
        assert total == 50

    def test_priority_ranking_matches_themes(self, agent1_output):
        theme_names = {t.name for t in agent1_output.themes}
        ranking_names = set(agent1_output.priority_ranking)
        assert theme_names == ranking_names

    def test_arr_at_risk_positive(self, agent1_output):
        assert agent1_output.total_arr_at_risk > 0

    def test_urgency_scores_within_range(self, agent1_output):
        for theme in agent1_output.themes:
            assert 0 <= theme.urgency_score <= 100

    def test_no_upstream_required(self):
        agent = FeedbackPipelineAgent()
        assert agent.required_upstream_agents == []

    def test_agent_identity(self):
        agent = FeedbackPipelineAgent()
        assert agent.name == "Customer Feedback Pipeline"
        assert agent.agent_number == 1
        assert agent.cognitive_function == "Pattern Recognition & Synthesis"


class TestDataScientistAgent:
    def test_produces_valid_output(self, agent1_output):
        agent = DataScientistAgent()
        output = agent.run({"agent_1": agent1_output})
        assert isinstance(output, Agent2Output)

    def test_has_correlations(self, agent2_output):
        assert len(agent2_output.correlations) > 0

    def test_correlations_in_range(self, agent2_output):
        for c in agent2_output.correlations:
            assert -1.0 <= c.correlation_strength <= 1.0

    def test_insights_use_readable_metric_names(self, agent2_output):
        for c in agent2_output.correlations:
            assert METRIC_LABELS[c.metric] in c.insight
            assert c.metric not in c.insight

    def test_has_cohort_analysis(self, agent2_output):
        assert len(agent2_output.cohort_analysis) > 0

    def test_has_funnel_analysis(self, agent2_output):
        assert len(agent2_output.funnel_analysis) > 0

    def test_funnel_narrows_and_drop_off_matches_values(self, agent2_output):
        stages = agent2_output.funnel_analysis
        assert stages[0].drop_off_pct == 0
        for prev, cur in itertools.pairwise(stages):
            assert cur.value <= prev.value, cur.stage_name
            expected = round((1 - cur.value / prev.value) * 100, 1)
            assert cur.drop_off_pct == expected, cur.stage_name

    def test_missing_upstream_raises(self):
        agent = DataScientistAgent()
        with pytest.raises(ValueError, match="validation failed"):
            agent.run({})

    def test_agent_identity(self):
        agent = DataScientistAgent()
        assert agent.agent_number == 2


class TestMetricsNarratorAgent:
    def test_produces_valid_output(self, agent1_output, agent2_output):
        agent = MetricsNarratorAgent()
        output = agent.run({"agent_1": agent1_output, "agent_2": agent2_output})
        assert isinstance(output, Agent3Output)

    def test_has_key_findings(self, agent3_output):
        assert len(agent3_output.key_findings) >= 3

    def test_has_leading_indicators(self, agent3_output):
        assert len(agent3_output.leading_indicators) >= 2

    def test_has_risk_factors(self, agent3_output):
        assert len(agent3_output.risk_factors) >= 2

    def test_opportunity_score_in_range(self, agent3_output):
        assert 0 <= agent3_output.opportunity_score <= 100

    def test_executive_summary_counts_critical_findings(self, agent3_output):
        findings = agent3_output.key_findings
        critical = sum(1 for f in findings if f.severity == "critical")
        assert critical < len(findings)  # the bundled data mixes severities
        assert (
            f"{len(findings)} key findings identified ({critical} critical)"
            in agent3_output.executive_summary
        )

    def test_mrr_decline_has_no_double_negative(self, agent3_output):
        mrr = next(f for f in agent3_output.key_findings if f.title == "MRR Decline Trajectory")
        change = abs(compute_trend_analysis()["mrr"]["change"])
        assert f"a {change}% decline" in mrr.evidence
        assert "a -" not in mrr.evidence

    def test_arr_concentration_gives_share_of_total(self, agent1_output, agent3_output):
        finding = next(
            f for f in agent3_output.key_findings if f.title == "ARR Concentration in Top Theme"
        )
        top = agent1_output.themes[0]
        share = top.total_arr_impact / agent1_output.total_arr_at_risk * 100
        assert f"{share:.1f}% of the ${agent1_output.total_arr_at_risk:,}" in finding.evidence

    def test_executive_summary_not_empty(self, agent3_output):
        assert len(agent3_output.executive_summary) > 20

    def test_agent_identity(self):
        agent = MetricsNarratorAgent()
        assert agent.agent_number == 3


class TestChiefOfStaffAgent:
    def test_produces_valid_output(self, agent1_output, agent2_output, agent3_output):
        agent = ChiefOfStaffAgent()
        output = agent.run(
            {
                "agent_1": agent1_output,
                "agent_2": agent2_output,
                "agent_3": agent3_output,
            }
        )
        assert isinstance(output, Agent4Output)

    def test_has_multiple_options(self, agent4_output):
        assert len(agent4_output.options) >= 3

    def test_has_premortem(self, agent4_output):
        assert len(agent4_output.premortem) >= 3

    def test_has_recommendation(self, agent4_output):
        assert len(agent4_output.recommendation) > 10

    def test_resource_requirements_present(self, agent4_output):
        assert "engineering_headcount" in agent4_output.resource_requirements

    def test_agent_identity(self):
        agent = ChiefOfStaffAgent()
        assert agent.agent_number == 4

    def test_option_a_only_names_top_themes(self, agent1_output, agent4_output):
        description = agent4_output.options[0].description.lower()
        for name in agent1_output.priority_ranking[3:]:
            assert name.lower() not in description, name

    def test_option_b_names_two_distinct_themes(self, agent1_output, agent4_output):
        by_arr = sorted(agent1_output.themes, key=lambda t: t.total_arr_impact, reverse=True)
        first, second = by_arr[0].name, by_arr[1].name
        description = agent4_output.options[1].description
        assert f"({first} and {second})" in description
        assert description.count(first) == 1

    def test_option_a_arr_claim_matches_top_themes(self, agent1_output, agent4_output):
        top = agent1_output.priority_ranking[:3]
        top_arr = sum(t.total_arr_impact for t in agent1_output.themes if t.name in top)
        assert any(f"${top_arr:,} of the" in pro for pro in agent4_output.options[0].pros)


class TestPRDArchitectAgent:
    def test_produces_valid_output(
        self, agent1_output, agent2_output, agent3_output, agent4_output
    ):
        agent = PRDArchitectAgent()
        output = agent.run(
            {
                "agent_1": agent1_output,
                "agent_2": agent2_output,
                "agent_3": agent3_output,
                "agent_4": agent4_output,
            }
        )
        assert isinstance(output, Agent5Output)

    def test_has_user_stories(self, agent5_output):
        assert len(agent5_output.user_stories) >= 3

    def test_has_technical_requirements(self, agent5_output):
        assert len(agent5_output.technical_requirements) >= 5

    def test_prd_content_substantial(self, agent5_output):
        assert len(agent5_output.content) > 500

    def test_has_success_metrics(self, agent5_output):
        assert len(agent5_output.success_metrics) >= 3

    def test_agent_identity(self):
        agent = PRDArchitectAgent()
        assert agent.agent_number == 5

    def test_problem_statement_uses_nps_points(self, agent5_output):
        trends = compute_trend_analysis()
        start, end = trends["nps"]["start"], trends["nps"]["end"]
        statement = agent5_output.problem_statement
        assert "opportunity points" not in statement
        assert f"NPS dropped {start - end} points (from {start} to {end})" in statement

    def test_problem_statement_reconciles_top_theme_arr(self, agent1_output, agent5_output):
        top = agent1_output.priority_ranking[:3]
        top_arr = sum(t.total_arr_impact for t in agent1_output.themes if t.name in top)
        statement = agent5_output.problem_statement
        assert f"${top_arr:,} of the ${agent1_output.total_arr_at_risk:,} ARR at risk" in statement
        assert f"{top[1]}, and {top[2]}" in statement


class TestStakeholderTranslatorAgent:
    def test_produces_valid_output(
        self, agent1_output, agent2_output, agent3_output, agent4_output, agent5_output
    ):
        agent = StakeholderTranslatorAgent()
        output = agent.run(
            {
                "agent_1": agent1_output,
                "agent_2": agent2_output,
                "agent_3": agent3_output,
                "agent_4": agent4_output,
                "agent_5": agent5_output,
            }
        )
        assert isinstance(output, Agent6Output)

    def test_has_five_communications(self, agent6_output):
        assert len(agent6_output.communications) == 5

    def test_all_audiences_covered(self, agent6_output):
        expected = {"engineering", "executive", "board", "customer", "sales"}
        assert set(agent6_output.communications.keys()) == expected

    def test_each_communication_has_content(self, agent6_output):
        for audience, comm in agent6_output.communications.items():
            assert len(comm.content) > 20, f"{audience} communication is too short"
            assert len(comm.key_points) >= 1

    def test_workstreams_follow_top_themes(self, agent1_output, agent6_output):
        top = agent1_output.priority_ranking[:3]
        engineering = agent6_output.communications["engineering"].content
        customer = agent6_output.communications["customer"].content
        for name in top:
            heading = WORKSTREAMS[name].heading
            assert f". {heading}**" in engineering
            assert f"**{heading}**" in customer
        # Authentication ranks outside the top three in the bundled data.
        assert "Authentication" not in top
        assert WORKSTREAMS["Authentication"].heading not in engineering
        for audience in ("board", "customer", "sales"):
            content = agent6_output.communications[audience].content
            assert "authentication" not in content.lower(), audience

    def test_unknown_theme_gets_generic_workstream(self, agent1_output):
        theme = agent1_output.themes[0].model_copy(update={"name": "Widget Sync"})
        ws = _workstream(theme)
        assert ws.heading == "Widget Sync"
        assert ws.short == "widget sync"
        assert any(str(theme.ticket_count) in item for item in ws.engineering)

    def test_metrics_come_from_trend_data(
        self, monkeypatch, agent1_output, agent3_output, agent4_output, agent5_output
    ):
        import pipeline.agents.stakeholder_translator as translator

        trends = compute_trend_analysis()
        trends["nps"] = {**trends["nps"], "start": 50, "end": 40, "change": -20.0}
        trends["churn_rate"] = {**trends["churn_rate"], "start": 1.5, "end": 3.0, "change": 100.0}
        trends["csat"] = {**trends["csat"], "start": 90, "end": 70}
        monkeypatch.setattr(translator, "compute_trend_analysis", lambda: trends)
        output = StakeholderTranslatorAgent().run(
            {
                "agent_1": agent1_output,
                "agent_2": None,
                "agent_3": agent3_output,
                "agent_4": agent4_output,
                "agent_5": agent5_output,
            }
        )
        executive = output.communications["executive"].content
        board = output.communications["board"]
        assert "Declined from 50 to 40 (−20%)" in executive
        assert "Increased from 1.5% to 3.0% (+100%)" in executive
        assert "Churn reduction: 3.0% → ≤2.5%" in executive
        assert "Declined from 90 to 70" in board.content
        assert "NPS declined 20%, churn rose from 1.5% to 3.0% in 6 months" in board.key_points

    def test_executive_call_to_action_states_deadline_once(self, agent4_output, agent6_output):
        cta = agent6_output.communications["executive"].call_to_action
        assert cta.endswith(f"within {agent4_output.decision_deadline}.")
        assert cta.count("sprint planning") == agent4_output.decision_deadline.count(
            "sprint planning"
        )

    def test_correct_tones(self, agent6_output):
        expected_tones = {
            "engineering": "technical",
            "executive": "strategic",
            "board": "formal",
            "customer": "empathetic",
            "sales": "persuasive",
        }
        for audience, expected_tone in expected_tones.items():
            assert agent6_output.communications[audience].tone == expected_tone

    def test_agent_identity(self):
        agent = StakeholderTranslatorAgent()
        assert agent.agent_number == 6


class TestContextAccumulation:
    """Test that context flows correctly through the pipeline."""

    def test_agent2_receives_agent1(self, agent1_output):
        agent = DataScientistAgent()
        # Should NOT raise
        output = agent.run({"agent_1": agent1_output})
        assert output is not None

    def test_agent3_requires_both_upstream(self, agent1_output):
        agent = MetricsNarratorAgent()
        # Missing agent_2 should fail validation and name what is missing
        with pytest.raises(
            UpstreamMissingError, match="missing upstream output\\(s\\) agent_2$"
        ) as exc:
            agent.run({"agent_1": agent1_output})
        assert exc.value.missing == ["agent_2"]
        assert exc.value.agent_name == "Metrics Narrator"

    def test_full_chain_succeeds(self):
        """Run the full chain sequentially and verify all outputs."""
        context = {}

        a1 = FeedbackPipelineAgent()
        context["agent_1"] = a1.run(context)
        assert isinstance(context["agent_1"], Agent1Output)

        a2 = DataScientistAgent()
        context["agent_2"] = a2.run(context)
        assert isinstance(context["agent_2"], Agent2Output)

        a3 = MetricsNarratorAgent()
        context["agent_3"] = a3.run(context)
        assert isinstance(context["agent_3"], Agent3Output)

        a4 = ChiefOfStaffAgent()
        context["agent_4"] = a4.run(context)
        assert isinstance(context["agent_4"], Agent4Output)

        a5 = PRDArchitectAgent()
        context["agent_5"] = a5.run(context)
        assert isinstance(context["agent_5"], Agent5Output)

        a6 = StakeholderTranslatorAgent()
        context["agent_6"] = a6.run(context)
        assert isinstance(context["agent_6"], Agent6Output)


class TestFormatOutput:
    """Every agent's console summary must say something beyond its own name."""

    @pytest.mark.parametrize("number", [1, 2, 3, 4, 5, 6])
    def test_summary_has_content(
        self,
        number,
        agent1_output,
        agent2_output,
        agent3_output,
        agent4_output,
        agent5_output,
        agent6_output,
    ):
        agents = {
            1: (FeedbackPipelineAgent(), agent1_output),
            2: (DataScientistAgent(), agent2_output),
            3: (MetricsNarratorAgent(), agent3_output),
            4: (ChiefOfStaffAgent(), agent4_output),
            5: (PRDArchitectAgent(), agent5_output),
            6: (StakeholderTranslatorAgent(), agent6_output),
        }
        agent, output = agents[number]
        summary = agent.format_output(output)
        prefix = f"[{agent.name}]"
        assert summary.startswith(prefix)
        assert len(summary[len(prefix) :].strip()) >= 20

    def test_stakeholder_summary_names_audiences(self, agent6_output):
        summary = StakeholderTranslatorAgent().format_output(agent6_output)
        for audience in agent6_output.communications:
            assert audience in summary

    def test_long_summary_is_cut_at_a_word_boundary(self, agent3_output):
        summary = agent3_output.executive_summary
        assert len(summary) > SUMMARY_MAX_CHARS  # the bundled summary is long
        text = MetricsNarratorAgent().format_output(agent3_output)
        body = text[len("[Metrics Narrator] ") :]
        assert body.endswith("…")
        assert len(body) <= SUMMARY_MAX_CHARS
        assert summary.startswith(body[:-1])
        assert summary[len(body) - 1] == " "  # cut falls between words

    def test_short_summary_is_unchanged(self, agent1_output):
        text = FeedbackPipelineAgent().format_output(agent1_output)
        assert text == f"[Customer Feedback Pipeline] {agent1_output.summary}"
