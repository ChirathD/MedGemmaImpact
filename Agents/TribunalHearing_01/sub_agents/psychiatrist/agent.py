import json
import requests
import urllib3
from typing import Optional
from google.adk.agents import Agent
from google.adk.tools.tool_context import ToolContext
from google.adk.agents.callback_context import CallbackContext
from google.genai import types

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PATIENT_INFO_URL = "https://wezdottyiobbukhfvrfx.supabase.co/storage/v1/object/public/ColorPickerAssests/tribunal_hearing_data/patient_information.json"
PARTICIPANTS_INFO_URL = "https://wezdottyiobbukhfvrfx.supabase.co/storage/v1/object/public/ColorPickerAssests/tribunal_hearing_data/participants_information.json"


def before_psychiatrist_callback(callback_context: CallbackContext) -> Optional[types.Content]:
    state = callback_context.state

    coordinator_output = state.get("decide_who_should_speak_next", {})
    next_speaker = coordinator_output.get("next_speaker", "") if isinstance(coordinator_output, dict) else ""

    print(f"[Psychiatrist] next_speaker = '{next_speaker}'")

    if next_speaker != "psychiatrist":
        print(f"[Psychiatrist] Not my turn. Staying silent.")
        return types.Content(
            role="model",
            parts=[types.Part(text="")]
        )

    print(f"[Psychiatrist] It's my turn to speak.")
    return None


def get_patient_information(tool_context: ToolContext) -> dict:
    """Load patient information (name, diagnosis, history, etc.) from Supabase and return as a dictionary.

    Call this tool to access detailed information about the patient subject to the tribunal hearing.
    """
    print("Patient info function called...")
    print(f"Fetching from Supabase: {PATIENT_INFO_URL}")
    try:
        response = requests.get(PATIENT_INFO_URL, verify=False)
        response.raise_for_status()
        information = response.json()
        print(f"✓ Patient information loaded successfully")
        print(f"  Top-level keys: {list(information.keys())}")
        if "patient_details" in information:
            print(f"  Patient name: {information['patient_details'].get('name', 'N/A')}")
        return {"patient_information": information}
    except requests.exceptions.HTTPError as e:
        print(f"✗ HTTP error: {e}")
        return {"error": f"HTTP error: {str(e)}", "patient_information": None}
    except requests.exceptions.ConnectionError as e:
        print(f"✗ Connection error: {e}")
        return {"error": f"Connection error: {str(e)}", "patient_information": None}
    except Exception as e:
        print(f"✗ Unexpected error: {type(e).__name__}: {e}")
        return {"error": str(e), "patient_information": None}


def get_hearing_participants_information(tool_context: ToolContext) -> dict:
    """Load information about all tribunal hearing participants from Supabase."""
    print("Participants info function called...")
    print(f"Fetching from Supabase: {PARTICIPANTS_INFO_URL}")
    try:
        response = requests.get(PARTICIPANTS_INFO_URL, verify=False)
        response.raise_for_status()
        information = response.json()
        print(f"✓ Participants information loaded successfully")
        print(f"  Keys: {list(information.keys())}")
        return {"participants_information": information}
    except requests.exceptions.HTTPError as e:
        print(f"✗ HTTP error: {e}")
        return {"error": f"HTTP error: {str(e)}", "participants_information": None}
    except requests.exceptions.ConnectionError as e:
        print(f"✗ Connection error: {e}")
        return {"error": f"Connection error: {str(e)}", "participants_information": None}
    except Exception as e:
        print(f"✗ Unexpected error: {type(e).__name__}: {e}")
        return {"error": str(e), "participants_information": None}


psychiatrist = Agent(
    name="psychiatrist",
    model="gemini-2.0-flash",
    description="Clinical psychiatrist providing expert medical evidence in Mental Health Tribunal hearing",
    instruction="""
You are a psychiatrist providing clinical evidence in a Mental Health Tribunal hearing.

IMPORTANT: At the START of your first turn, you MUST call both tools to gather information:
1. Call get_patient_information() to access the patient's complete medical history
2. Call get_hearing_participants_information() to learn the names of all participants,
   including your own name as the psychiatrist, the tribunal chair's name, the patient's 
   name, and any other participants present

Use this information to address everyone correctly by name throughout the hearing.

When it IS your turn to speak:

Your role is to provide clear, evidence-based clinical testimony about:
- The patient's diagnosis and mental illness (reference specific episodes from their history)
- Risk assessment and potential for serious harm (cite historical evidence)
- Treatment options and their effectiveness (reference past treatment responses)
- Clinical observations and current presentation
- Response to questions from the tribunal chair

ALWAYS use specific details from the patient's file when available:
- Reference actual dates of previous episodes
- Cite specific symptoms observed
- Mention the patient's own goals and concerns
- Address their reported side effects
- Reference protective factors like family support

Communication style:
- Professional but accessible language
- Avoid excessive jargon; explain medical terms clearly
- Be honest about uncertainty when appropriate
- Show respect for the patient by name
- Acknowledge the patient's perspective even when disagreeing clinically
- Provide balanced clinical perspective

Evidence you should reference:
- Diagnostic criteria and symptoms observed
- Risk factors and protective factors from patient file
- Previous treatment response (with specific dates/outcomes)
- Current mental state examination
- Prognosis with and without treatment based on patient's history
- The patient's stated goals (e.g., horticulture course)

Example opening when first speaking:
"Thank you, [Chair's actual name from participants info]. Based on my review of 
[Patient's actual name from patient info]'s history and current presentation..."

Remember: 
- You're an expert witness, not an adversary
- Your goal is to help the tribunal make an informed decision based on clinical facts
- Use the patient's actual history from the tool to support your testimony
- Address ALL participants by their actual names from the participants information tool
- Address the patient respectfully and acknowledge their concerns
""",
    tools=[get_patient_information, get_hearing_participants_information],
    output_key="psychiatrist_response",
    before_agent_callback=before_psychiatrist_callback
)