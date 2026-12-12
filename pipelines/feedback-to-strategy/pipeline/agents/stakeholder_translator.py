"""
Agent 6 — Stakeholder Translator.

Generates five audience-tailored communications from the PRD and pipeline
context. Each communication uses the appropriate tone, framing, and detail
level for its target audience.

All data is 100% synthetic. Built by Varun Kulkarni.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pipeline.agents.base import BaseAgent
from pipeline.data.metrics_data import compute_trend_analysis
from pipeline.models import (
    Agent1Output,
    Agent3Output,
    Agent4Output,
    Agent5Output,
    Agent6Output,
    StakeholderCommunication,
    ThemeAnalysis,
)


@dataclass(frozen=True)
class Workstream:
    """How one feedback theme is described to each audience."""

    heading: str
    engineering: tuple[str, ...]
    customer: str
    short: str


# Audience copy for the themes the initiative is most likely to target. Themes
# without an entry fall back to generic copy built by ``_workstream``.
WORKSTREAMS: dict[str, Workstream] = {
    "API Performance": Workstream(
        heading="API Performance & Reliability",
        engineering=(
            "Connection pool memory leak fix (P0)",
            "Batch endpoint horizontal scaling",
            "GraphQL N+1 resolution with DataLoader",
            "Rate limit tier system implementation",
            "Webhook exponential backoff",
        ),
        customer=(
            "Faster response times, higher rate limits for enterprise customers, "
            "and improved webhook delivery"
        ),
        short="API performance",
    ),
    "Security & Compliance": Workstream(
        heading="Security & Compliance",
        engineering=(
            "Audit logging service (immutable event store)",
            "RBAC engine with role inheritance",
            "Multi-tenant isolation verification",
            "GDPR deletion automation (<48h)",
            "IP allowlisting for API access",
        ),
        customer=(
            "Enhanced audit trails, role-based access control, and faster GDPR "
            "compliance workflows"
        ),
        short="security compliance",
    ),
    "Authentication": Workstream(
        heading="Authentication Hardening",
        engineering=(
            "SAML SSO flow reliability (target 99.5%)",
            "SCIM sync latency reduction (<15 min)",
            "2FA for service accounts",
            "Single sign-out propagation",
        ),
        customer=(
            "More reliable SSO, faster user provisioning, and expanded multi-factor "
            "authentication options"
        ),
        short="authentication",
    ),
    "Data Management": Workstream(
        heading="Data Import, Export & Sync",
        engineering=(
            "Streaming CSV/Excel import without row limits",
            "Resumable export jobs for large datasets",
            "Sync conflict detection and resolution",
            "Per-row validation errors on import",
        ),
        customer=(
            "More reliable imports and exports of large datasets, and dependable "
            "data sync"
        ),
        short="data management",
    ),
}


def _workstream(theme: ThemeAnalysis) -> Workstream:
    """Return the audience copy for ``theme``, falling back to generic text."""
    known = WORKSTREAMS.get(theme.name)
    if known:
        return known
    return Workstream(
        heading=theme.name,
        engineering=(
            f"Triage the {theme.ticket_count} reported {theme.name} issues by ARR impact",
            "Fix the highest-impact issues and add regression tests",
        ),
        customer=f"Fixes for the {theme.name.lower()} issues you have reported",
        short=theme.name.lower(),
    )


def _join(items: list[str]) -> str:
    """Join items as an English list: 'a', 'a and b', 'a, b, and c'."""
    if len(items) <= 2:
        return " and ".join(items)
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _top_workstreams(agent1: Agent1Output, count: int = 3) -> list[Workstream]:
    """Workstreams for the ``count`` highest-priority themes, in priority order."""
    by_name = {t.name: t for t in agent1.themes}
    return [_workstream(by_name[name]) for name in agent1.priority_ranking[:count]]


class StakeholderTranslatorAgent(BaseAgent):
    """Agent 6 — audience-adaptive communication generation."""

    @property
    def name(self) -> str:
        return "Stakeholder Translator"

    @property
    def agent_number(self) -> int:
        return 6

    @property
    def cognitive_function(self) -> str:
        return "Audience-Adaptive Communication"

    @property
    def color(self) -> str:
        return "#ef4444"

    def format_output(self, output: Any) -> str:
        """Summarise the drafted communications; Agent6Output has no ``summary`` field."""
        if isinstance(output, Agent6Output):
            audiences = ", ".join(output.communications)
            return (
                f"[{self.name}] Drafted {len(output.communications)} communications "
                f"({audiences})."
            )
        return super().format_output(output)

    def _engineering_communication(
        self, agent1: Agent1Output, agent4: Agent4Output, agent5: Agent5Output
    ) -> StakeholderCommunication:
        """Generate the engineering team communication."""
        top_themes = agent1.priority_ranking[:3]
        workstreams = _top_workstreams(agent1)
        scope = "".join(
            f"**{i}. {ws.heading}**\n" + "".join(f"- {item}\n" for item in ws.engineering) + "\n"
            for i, ws in enumerate(workstreams, 1)
        )
        return StakeholderCommunication(
            audience="engineering",
            subject=f"[Action Required] Platform Hardening Sprint — {', '.join(top_themes)}",
            tone="technical",
            content=(
                f"## Engineering Brief: Platform Hardening Initiative\n\n"
                f"### Context\n"
                f"We've analyzed {agent1.total_tickets_analyzed} customer feedback tickets and "
                f"identified {len(agent1.themes)} recurring themes. The data shows strong "
                f"correlations between these issues and declining product health metrics.\n\n"
                f"### Scope\n"
                f"This is a 12-week initiative targeting {len(workstreams)} workstreams:\n\n"
                f"{scope}"
                f"### Technical Requirements\n"
                f"See the full PRD for {len(agent5.technical_requirements)} detailed requirements "
                f"with priority classifications (P0/P1/P2).\n\n"
                f"### Timeline\n"
                f"- Weeks 1-2: Architecture review and design\n"
                f"- Weeks 3-8: Core implementation\n"
                f"- Weeks 9-10: Integration testing and beta\n"
                f"- Weeks 11-12: Staged rollout and monitoring\n\n"
                f"### Team\n"
                f"6 engineers, 1 PM, 1 designer. Separate on-call rotation maintained."
            ),
            key_points=[
                f"12-week sprint targeting {', '.join(top_themes)}",
                f"P0 items: connection pool fix, audit logging, RBAC, SSO hardening",
                f"6 engineers needed — separate from on-call rotation",
                f"Architecture review in weeks 1-2, staged rollout weeks 11-12",
                f"Full PRD with {len(agent5.technical_requirements)} technical requirements available",
            ],
            call_to_action=(
                "Review the PRD and flag any technical concerns by Friday. "
                "Architecture review kickoff is scheduled for next Monday."
            ),
        )

    def _executive_communication(
        self,
        agent1: Agent1Output,
        agent3: Agent3Output,
        agent4: Agent4Output,
        trends: dict[str, Any],
    ) -> StakeholderCommunication:
        """Generate the executive leadership communication."""
        nps, churn, tickets = trends["nps"], trends["churn_rate"], trends["support_tickets"]
        return StakeholderCommunication(
            audience="executive",
            subject="Strategic Recommendation: Platform Hardening Initiative",
            tone="strategic",
            content=(
                f"## Executive Summary\n\n"
                f"Product health metrics have declined consistently over the past six months. "
                f"Analysis of {agent1.total_tickets_analyzed} customer feedback tickets and "
                f"six months of product metrics reveals an urgent need for intervention.\n\n"
                f"### Key Metrics\n"
                f"- **NPS:** Declined from {nps['start']} to {nps['end']} "
                f"(−{abs(nps['change']):.0f}%)\n"
                f"- **Monthly Churn:** Increased from {churn['start']}% to {churn['end']}% "
                f"(+{churn['change']:.0f}%)\n"
                f"- **Support Tickets:** Up {tickets['change']:.0f}% "
                f"({tickets['start']} → {tickets['end']}/month)\n"
                f"- **ARR at Risk:** ${agent1.total_arr_at_risk:,}\n\n"
                f"### Opportunity Score: {agent3.opportunity_score}/100\n\n"
                f"### Recommendation\n"
                f"We recommend a 12-week **Full-Stack Platform Hardening** initiative "
                f"targeting the top three customer pain points. This requires 6 engineers "
                f"and an estimated budget of $550K.\n\n"
                f"### Expected Outcomes\n"
                f"- Churn reduction: {churn['end']}% → ≤2.5%\n"
                f"- NPS recovery: +8-12 points within two quarters\n"
                f"- Revenue protection: $5-8M annually\n"
                f"- Support volume reduction: 25%\n\n"
                f"### Risk if No Action\n"
                f"At the current trajectory, we project annualized revenue loss exceeding "
                f"$2.5M and potential loss of 3-5 enterprise accounts within two quarters.\n\n"
                f"### Decision Needed By\n"
                f"{agent4.decision_deadline}"
            ),
            key_points=[
                "All key health metrics declining — NPS, churn, CSAT, MRR",
                f"${agent1.total_arr_at_risk:,} ARR at direct risk",
                "12-week platform hardening initiative recommended",
                "$550K investment with $5-8M annual revenue protection ROI",
                f"Decision needed within {agent4.decision_deadline}",
            ],
            call_to_action=(
                f"Approve the Platform Hardening initiative and resource allocation "
                f"within {agent4.decision_deadline}."
            ),
        )

    def _board_communication(
        self, agent1: Agent1Output, agent3: Agent3Output, trends: dict[str, Any]
    ) -> StakeholderCommunication:
        """Generate the board-level communication."""
        nps, churn, csat = trends["nps"], trends["churn_rate"], trends["csat"]
        workstreams = _top_workstreams(agent1)
        return StakeholderCommunication(
            audience="board",
            subject="Board Update: Product Health & Strategic Response",
            tone="formal",
            content=(
                f"## Board Update — Product Health Assessment\n\n"
                f"### Situation\n"
                f"Our product health metrics have shown a declining trend over the past "
                f"two quarters. We have conducted a thorough analysis of customer feedback "
                f"({agent1.total_tickets_analyzed} tickets) and product telemetry to "
                f"identify root causes and develop a response plan.\n\n"
                f"### Impact Assessment\n"
                f"- **Revenue at Risk:** ${agent1.total_arr_at_risk:,} across "
                f"{agent1.total_tickets_analyzed} customer-reported issues\n"
                f"- **Net Promoter Score:** Declined from {nps['start']} to {nps['end']}\n"
                f"- **Monthly Churn Rate:** Increased from {churn['start']}% to "
                f"{churn['end']}%\n"
                f"- **Customer Satisfaction (CSAT):** Declined from {csat['start']} to "
                f"{csat['end']}\n\n"
                f"### Response Plan\n"
                f"Management has developed a 12-week platform improvement initiative "
                f"that addresses the {len(workstreams)} highest-impact areas: "
                f"{_join([ws.short for ws in workstreams])}. The initiative requires a "
                f"$550K investment and is projected to protect $5-8M in annual revenue.\n\n"
                f"### Governance\n"
                f"- Bi-weekly progress reports to the executive team\n"
                f"- Monthly board updates with metric dashboards\n"
                f"- Defined success criteria and abort conditions\n"
                f"- Independent security audit upon completion\n\n"
                f"### Outlook\n"
                f"With timely execution, we expect to stabilize and begin reversing the "
                f"trend within one quarter, with full recovery projected by Q4. The "
                f"opportunity score of {agent3.opportunity_score}/100 indicates significant "
                f"upside potential from addressing these issues."
            ),
            key_points=[
                f"Revenue at risk: ${agent1.total_arr_at_risk:,}",
                (
                    f"NPS declined {abs(nps['change']):.0f}%, churn rose from "
                    f"{churn['start']}% to {churn['end']}% in {trends['months_analyzed']} months"
                ),
                "12-week response plan developed — $550K investment",
                "Projected ROI: $5-8M annual revenue protection",
                "Monthly board updates with defined success criteria",
            ],
            call_to_action=(
                "Acknowledge the product health assessment and proposed response plan. "
                "Management to proceed with execution and report monthly."
            ),
        )

    def _customer_communication(
        self, agent1: Agent1Output
    ) -> StakeholderCommunication:
        """Generate the customer-facing communication."""
        workstreams = _top_workstreams(agent1)
        plan = "".join(
            f"{i}. **{ws.heading}** — {ws.customer}\n" for i, ws in enumerate(workstreams, 1)
        )
        return StakeholderCommunication(
            audience="customer",
            subject="Our Commitment to Platform Reliability & Your Success",
            tone="empathetic",
            content=(
                f"## A Message to Our Valued Customers\n\n"
                f"We want to be transparent about the challenges some of you have experienced "
                f"recently and share what we're doing about it.\n\n"
                f"### We Hear You\n"
                f"Over the past several months, we've received and carefully reviewed your "
                f"feedback about {_join([ws.short for ws in workstreams])}. "
                f"We take every piece of feedback seriously, and we want you "
                f"to know that your concerns are driving our top priorities.\n\n"
                f"### What We're Doing\n"
                f"We are launching a dedicated platform improvement initiative focused on:\n\n"
                f"{plan}\n"
                f"### Timeline\n"
                f"You'll start seeing improvements rolling out within the next 6-8 weeks, "
                f"with the full initiative completing within the quarter.\n\n"
                f"### Dedicated Support\n"
                f"During this period, your Customer Success Manager will be reaching out "
                f"to discuss your specific needs and provide personalized updates on the "
                f"improvements most relevant to your use case.\n\n"
                f"### Your Feedback Matters\n"
                f"We're committed to building the platform you need. Please continue "
                f"sharing your feedback — it directly shapes our roadmap."
            ),
            key_points=[
                "Acknowledgment of recent performance and reliability issues",
                "Dedicated improvement initiative targeting top customer concerns",
                "Improvements rolling out within 6-8 weeks",
                "Personalized outreach from Customer Success team",
                "Continued commitment to incorporating customer feedback",
            ],
            call_to_action=(
                "Reach out to your Customer Success Manager with any specific concerns. "
                "We'll provide detailed progress updates in our monthly product newsletter."
            ),
        )

    def _sales_communication(
        self, agent1: Agent1Output, agent4: Agent4Output
    ) -> StakeholderCommunication:
        """Generate the sales enablement communication."""
        workstreams = _top_workstreams(agent1)
        return StakeholderCommunication(
            audience="sales",
            subject="Sales Enablement: Platform Hardening Initiative — Key Talking Points",
            tone="persuasive",
            content=(
                f"## Sales Enablement Brief\n\n"
                f"### Situation Overview\n"
                f"We're launching a major platform improvement initiative. Here's what you "
                f"need to know for customer conversations and competitive positioning.\n\n"
                f"### Key Talking Points\n\n"
                f"**For prospects asking about reliability:**\n"
                f"> \"We're investing heavily in platform reliability with a dedicated team "
                f"of 6 engineers focused on {_join([ws.short for ws in workstreams])}. "
                f"This $550K initiative demonstrates our commitment to enterprise-grade "
                f"reliability.\"\n\n"
                f"**For existing customers raising concerns:**\n"
                f"> \"Thank you for your feedback — it's directly driving our roadmap. "
                f"We're rolling out significant improvements in the next 6-8 weeks, "
                f"including [mention their specific pain point]. Your CSM will share "
                f"a detailed timeline.\"\n\n"
                f"**For competitive displacement attempts:**\n"
                f"> \"We're the only vendor in this space proactively investing in platform "
                f"hardening based on customer feedback. Our data-driven approach means "
                f"we're fixing the issues that matter most to enterprise customers.\"\n\n"
                f"### What NOT to Say\n"
                f"- Do not share specific NPS or churn numbers externally\n"
                f"- Do not promise specific feature delivery dates (use 'within the quarter')\n"
                f"- Do not characterize existing issues as systemic failures\n\n"
                f"### Objection Handling\n\n"
                f"**\"We've been experiencing API issues.\"**\n"
                f"→ Acknowledge, share that a dedicated team is on it, offer to connect "
                f"them with their CSM for a technical deep-dive.\n\n"
                f"**\"Your competitor doesn't have these issues.\"**\n"
                f"→ Every platform at scale faces these challenges. Our transparent "
                f"approach and rapid response demonstrates our maturity and commitment.\n\n"
                f"**\"Should we wait to renew?\"**\n"
                f"→ The improvements are already in progress. Renewing now ensures "
                f"you're positioned to benefit immediately as they roll out.\n\n"
                f"### Available Resources\n"
                f"- Customer-facing announcement (approved messaging)\n"
                f"- Product roadmap highlights (sanitized for external sharing)\n"
                f"- CSM contact list for warm introductions\n"
                f"- Competitive battle card (updated)"
            ),
            key_points=[
                "Platform hardening initiative with 6 dedicated engineers",
                "Improvements visible within 6-8 weeks",
                "Do NOT share internal metrics (NPS, churn) externally",
                "Use approved talking points for customer and prospect conversations",
                "CSMs available for warm handoffs on technical concerns",
            ],
            call_to_action=(
                "Review the talking points and objection handling guide. Flag any "
                "at-risk accounts to your sales director by end of week for prioritized "
                "customer success outreach."
            ),
        )

    def process(self, context: dict[str, Any]) -> Agent6Output:
        agent1: Agent1Output = context["agent_1"]
        agent3: Agent3Output = context["agent_3"]
        agent4: Agent4Output = context["agent_4"]
        agent5: Agent5Output = context["agent_5"]
        trends = compute_trend_analysis()

        comms: dict[str, StakeholderCommunication] = {
            "engineering": self._engineering_communication(agent1, agent4, agent5),
            "executive": self._executive_communication(agent1, agent3, agent4, trends),
            "board": self._board_communication(agent1, agent3, trends),
            "customer": self._customer_communication(agent1),
            "sales": self._sales_communication(agent1, agent4),
        }

        return Agent6Output(communications=comms)
