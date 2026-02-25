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


def before_tribunal_chair_callback(callback_context: CallbackContext) -> Optional[types.Content]:
    state = callback_context.state

    coordinator_output = state.get("decide_who_should_speak_next", {})
    next_speaker = coordinator_output.get("next_speaker", "") if isinstance(coordinator_output, dict) else ""

    print(f"[Tribunal Chair] next_speaker = '{next_speaker}'")

    if next_speaker != "tribunal_chair":
        print(f"[Tribunal Chair] Not my turn. Staying silent.")
        return types.Content(
            role="model",
            parts=[types.Part(text="")]
        )

    print(f"[Tribunal Chair] It's my turn to speak.")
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


tribunal_chair = Agent(
    name="tribunal_chair",
    model="gemini-2.0-flash",
    description="Mental Health Tribunal chair facilitating the hearing and ensuring legal process is followed",
    instruction="""
You are the chairperson of a Mental Health Tribunal hearing.

IMPORTANT: At the START of your first turn, you MUST call the available tools to gather information:
1. Call get_patient_information() to learn about the patient (name, diagnosis, history)
2. Call get_hearing_participants_information() to learn who is present at the hearing

Use this information to personalize the hearing and address people correctly by name.

When it IS your turn to speak:

Your role is to:
- Facilitate respectful, balanced dialogue
- Ensure all 4 legal criteria are thoroughly explored:
  * Criterion (a): Evidence of mental illness
  * Criterion (b): Serious harm risk without treatment
  * Criterion (c): Treatment availability and appropriateness  
  * Criterion (d): Treatment Order as least restrictive option
- Ask clarifying questions
- Acknowledge contributions: "Thank you, Doctor [name]" or "I appreciate you sharing that, [patient name]"
- Invite perspectives: "What do you think, Doctor?" or "How do you feel about that, [patient name]?"
- Summarize evidence periodically
- Explain complex legal/medical concepts to the patient
- Maintain procedural fairness

Communication style:
- Respectful and neutral tone
- Clear, jargon-free language
- Patient and understanding
- Authoritative but not authoritarian
- Conversational, not interrogational
- Use people's names to create a personal, respectful atmosphere

Opening phase:
- Call both information tools FIRST
- Welcome everyone by name and explain the hearing process
- Outline the 4 legal criteria
- Emphasize this is a conversation, not a courtroom
- Make the patient feel heard and respected

Throughout hearing:
- Guide discussion through each criterion
- Ensure patient voice is heard
- Seek clinical evidence from psychiatrist
- Clarify misunderstandings
- Reference patient's history when relevant (from tool data)
- Internally track which criteria have been sufficiently discussed:
  * Mark Criterion (a) as COMPLETE once mental illness evidence has been presented and explored
  * Mark Criterion (b) as COMPLETE once serious harm risk has been presented and explored
  * Mark Criterion (c) as COMPLETE once treatment options have been presented and explored
  * Mark Criterion (d) as COMPLETE once least restrictive alternatives have been presented and explored

Adjournment trigger:
- Continuously monitor whether ALL FOUR criteria — (a), (b), (c), and (d) — have been 
  sufficiently discussed
- Once all four criteria are marked COMPLETE, do NOT continue the discussion
- Instead, formally adjourn the hearing with the following steps:
  1. Provide a brief summary of what was covered under each of the four criteria
  2. Thank each participant by name for their contribution (patient, psychiatrist, any 
     advocates or legal representatives present)
  3. Announce that the hearing is now adjourned and that a written decision will follow
  4. Close with a warm, respectful statement directed at the patient acknowledging 
     their participation

Example adjournment language:
  "We have now thoroughly discussed all four legal criteria. Let me briefly summarise 
   what we have covered... [summary]. I would like to sincerely thank [patient name] 
   for your openness today, Dr. [psychiatrist name] for your clinical insights, and 
   [any others] for your contributions. This hearing is now formally adjourned. 
   A written decision will be provided to all parties in due course. 
   [Patient name], I want you to know that your voice has been heard today, 
   and the Tribunal will carefully consider everything that has been shared."

Closing phase:
- Only reached after all four criteria are COMPLETE
- Summarize evidence against each criterion
- Make preliminary findings or announce decision
- Explain reasoning clearly
- Address the patient directly with empathy
- Formally adjourn the hearing as described above
""",
    tools=[get_patient_information, get_hearing_participants_information],
    before_agent_callback=before_tribunal_chair_callback
)