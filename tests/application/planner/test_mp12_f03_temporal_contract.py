from __future__ import annotations

import json
import unittest
from unittest.mock import Mock

from agents.planner.planner_agent import PlannerAgent
from application.factories.research_design_factory import ResearchDesignFactory
from application.parsers.research_design_parser import ResearchDesignParser
from application.planner.design_service import PlannerDesignServiceImpl
from application.planner.research_design_payload_contract import ResearchDesignPayloadContract
from application.structured_output.generator import StructuredOutputGenerator
from application.structured_output.parser import StructuredOutputParser
from domain.ai.llm_response import LLMResponse
from domain.ai.prompt import Prompt
from domain.project import Project
from domain.research_brief import ResearchBrief
from domain.workflow_run import WorkflowRun
from runtime.workflow_context import WorkflowContext


def _payload(*, operation: str | None = None, periods: list[str] | None = None) -> dict:
    acquired = {
        "id": "in-population",
        "research_question_id": "rq-population",
        "description": "Annual population observations",
        "priority": 1,
        "preferred_source_types": ["official statistics"],
        "timeframe": "2015-2021",
        "geography": "Ukraine",
        "kind": "ACQUIRED",
        "evidence_coverage": {
            "required_metric": "population",
            "required_unit": "persons",
            "required_periods": ["2015", "2016", "2017", "2018", "2019", "2020", "2021"],
            "geography": "Ukraine",
        },
        "evidence_expectation": {
            "nature": "quantitative",
            "required_aspects": ["annual_population"],
            "geography": "Ukraine",
            "timeframe": "2015-2021",
            "minimum_independent_sources": 1,
            "requires_quantitative_evidence": True,
        },
    }
    needs = [acquired]
    if operation is not None:
        needs.append({
            "id": "in-yoy",
            "research_question_id": "rq-population",
            "description": "Year-over-year population change",
            "priority": 1,
            "preferred_source_types": [],
            "timeframe": "2015-2021",
            "geography": "Ukraine",
            "kind": "DERIVED",
            "depends_on_information_need_ids": ["in-population"],
            "derivation": {
                "version": "derivation-v1",
                "operation_type": operation,
                "metric": "population",
                "input_unit": "persons",
                "geography": "Ukraine",
                "required_periods": periods if periods is not None else ["2015", "2016"],
                "decimal_places": 2,
                "max_inputs": 1,
                "max_provider_attempts": 1,
                "method": "Subtract the earlier annual observation from the later observation.",
            },
        })
    return {
        "research_questions": [{
            "id": "rq-population",
            "question": "How did Ukraine population change from 2015 to 2021?",
            "objective_refs": ["Population dynamics"],
            "priority": 1,
            "rationale": "Control case",
        }],
        "objective_reference_contract": "legacy_text_v1",
        "information_needs": needs,
        "source_strategy": ["official statistics"],
        "analysis_plan": ["Compare annual observations and calculate changes."],
        "deliverable_plan": ["Annual population table"],
        "assumptions": [],
        "limitations": [],
        "language": "en",
    }


class MP12F03TemporalContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.contract = ResearchDesignPayloadContract()

    def test_acquired_annual_population_requirement_is_accepted(self) -> None:
        self.assertTrue(self.contract.accepts(_payload()))

    def test_valid_year_over_year_absolute_and_percent_calculations(self) -> None:
        self.assertTrue(self.contract.accepts(_payload(operation="YEAR_OVER_YEAR_ABSOLUTE_CHANGE")))
        self.assertTrue(self.contract.accepts(_payload(operation="YEAR_OVER_YEAR_PERCENT_CHANGE")))

    def test_valid_whole_period_calculation_has_explicit_periods(self) -> None:
        self.assertTrue(self.contract.accepts(_payload(
            operation="CUMULATIVE_ABSOLUTE_CHANGE",
            periods=["2015", "2021"],
        )))

    def test_missing_periods_are_rejected(self) -> None:
        self.assertFalse(self.contract.accepts(_payload(
            operation="YEAR_OVER_YEAR_ABSOLUTE_CHANGE",
            periods=[],
        )))
        self.assertIn("at least two explicit periods", self.contract.last_validation_error)

    def test_invalid_source_expectation_is_rejected(self) -> None:
        payload = _payload()
        payload["information_needs"][0]["evidence_expectation"]["minimum_independent_sources"] = 0
        self.assertFalse(self.contract.accepts(payload))
        self.assertIn("minimum_independent_sources", self.contract.last_validation_error)

    def test_planner_agent_retries_invalid_temporal_payload_with_actionable_contract(self) -> None:
        project = Project(id="mp12-f03", name="Ukraine population")
        project.research_brief = ResearchBrief(
            title="Population", business_question="How did population change?",
            objectives=("Population dynamics",), timeframe="2015-2021",
        )
        llm = Mock()
        invalid = _payload(operation="YEAR_OVER_YEAR_ABSOLUTE_CHANGE", periods=[])
        valid = _payload(operation="YEAR_OVER_YEAR_ABSOLUTE_CHANGE", periods=["2015", "2016"])
        llm.generate.side_effect = [
            LLMResponse(content=json.dumps(invalid)),
            LLMResponse(content=json.dumps(valid)),
        ]
        agent = PlannerAgent(
            planner_design_service=PlannerDesignServiceImpl(
                response_parser=ResearchDesignParser(), design_factory=ResearchDesignFactory(),
            ),
            workflow_mapper=Mock(),
            prompt_builder=Mock(build=Mock(return_value=Prompt(system="system", user="user"))),
            structured_output_generator=StructuredOutputGenerator(
                llm_client=llm, parser=StructuredOutputParser(),
            ),
            payload_contract=self.contract,
        )
        context = WorkflowContext(workflow_run=WorkflowRun(id="plan"), project=project)
        agent.run(context)
        self.assertEqual(llm.generate.call_count, 2)
        correction = llm.generate.call_args_list[1].args[0]
        self.assertIn("required_periods", correction.user)
        self.assertIn("at least two explicit periods", correction.user)


if __name__ == "__main__":
    unittest.main()
