/- UGCS-ENV-24 juanintelligence/fastapi-agent-debug: pytest_reward 1.0 iff pytest exit code ==0 else 0.0, weight [1.0]
   (source fastapi_agent_debug.py pytest_reward; exit 999 fallback line). Basis points x10000. -/
def pytest_reward_bp (exitCode : Int) : Int := if exitCode = 0 then 10000 else 0
example : pytest_reward_bp 0 = 10000 := by decide
example : pytest_reward_bp 1 = 0 := by decide
example : pytest_reward_bp 999 = 0 := by decide
example : pytest_reward_bp (-1) = 0 := by decide
