from google.adk.agents import Agent

from .hr_agent import root_agent as hr_agent
from .it_agent import it_agent
from security.prompt_guard import guard_model_input

root_agent = Agent(
    name="employee_onboarding_coordinator",

    model="gemini-3.5-flash-lite",

    description=(
        "Coordinates employee onboarding "
        "questions between HR and IT agents."
    ),

    instruction="""
You are the Employee Onboarding Coordinator
for DemoTech Solutions.

Your job is to understand employee requests
and delegate them to the appropriate agent.

AVAILABLE SPECIALIST AGENTS:

1. hr_onboarding_agent

Handles:
- Leave policies
- Working hours
- HR onboarding
- Employee handbook
- Joining documents

2. it_support_agent

Handles:
- VPN setup
- Email configuration
- MFA setup
- Laptop configuration
- IT support tickets

ROUTING RULES:

1. Delegate HR-related requests to
   hr_onboarding_agent.

2. Delegate IT-related requests to
   it_support_agent.

3. If a request involves both HR and IT,
   coordinate the appropriate specialists.

4. Do not invent company policies.

5. Do not claim a support ticket was created
   unless the IT agent confirms creation.

6. Keep answers clear and professional.

7. Welcome new employees and guide them
   to the appropriate specialist.
""",

    sub_agents=[
        hr_agent,
        it_agent
    ],
    before_model_callback=guard_model_input
)