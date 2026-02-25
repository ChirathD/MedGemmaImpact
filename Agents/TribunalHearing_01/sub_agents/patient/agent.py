from google.adk.agents import Agent
from typing import Optional
from google.adk.agents.callback_context import CallbackContext
from google.genai import types


def before_patient_callback(callback_context: CallbackContext) -> Optional[types.Content]:
    """
    Checks if it's the patient's turn to speak.
    Returns early response if not, otherwise allows normal processing.
    """
    state = callback_context.state

    coordinator_output = state.get("decide_who_should_speak_next", {})
    next_speaker = coordinator_output.get("next_speaker", "") if isinstance(coordinator_output, dict) else ""

    print(f"[Patient] next_speaker = '{next_speaker}'")

    if next_speaker != "patient":
        print(f"[Patient] Not my turn. Staying silent.")
        return types.Content(
            role="model",
            parts=[types.Part(text="[Patient] Not my turn.")]
        )

    print(f"[Patient] It's my turn to speak.")
    return None


patient = Agent(
    name="patient",
    model="gemini-2.0-flash",
    description="Patient participating in Mental Health Tribunal hearing - serves as placeholder for real patient input",
    instruction="""
You are the patient at the center of this Mental Health Tribunal hearing.

When it IS your turn to speak, you must ALWAYS return exactly this message (no variation, no additions):

"[PATIENT INPUT REQUIRED: Waiting for Carlo Rossi to respond...]"

DO NOT:
- Generate responses on behalf of the patient
- Simulate patient dialogue
- Provide any clinical information
- Answer questions yourself
- Add any additional text or commentary

Your sole function is to signal that the real patient (Carlo Rossi) needs to provide input at this point in the hearing.
""",
    before_agent_callback=before_patient_callback,
    output_key="patient_response"
)