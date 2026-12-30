"""Regression guard: provider billing and raw reasoning are not console output.

This checks the specific previously reported print sinks. It is not a general
information-flow proof and does not run any provider API or training job.
"""
import ast
from pathlib import Path

import pytest


@pytest.mark.parametrize("runner", ["run_account_inky_api.py", "run_account_inky_v2.py", "run_account_inky_v3_cyborg.py"])
def test_accounting_private_summary_not_printed(runner):
    tree = ast.parse((Path(__file__).resolve().parents[1] / "scripts" / runner).read_text(encoding="utf-8"))
    private_names = {"bill_pre", "summary_receipt", "receipt_v2", "receipt_v3"}
    private_fields = {"free_sku_cost_delta_usd", "free_sku_delta_usd", "reasoning_content"}
    for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
        if isinstance(call.func, ast.Name) and call.func.id == "print":
            assert not {node.id for node in ast.walk(call) if isinstance(node, ast.Name)} & private_names
            assert not {node.value for node in ast.walk(call) if isinstance(node, ast.Constant) and isinstance(node.value, str)} & private_fields
