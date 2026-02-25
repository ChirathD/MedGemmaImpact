# from google.adk.agents import Agent, ParallelAgent, SequentialAgent
# from .sub_agents.psychiatrist.agent import psychiatrist
# from .sub_agents.tribunal_chair.agent import tribunal_chair
# from .sub_agents.tribunal_hearing_coordinator import tribunal_hearing_coordinator
# from pydantic import BaseModel, Field 

# class FinalAnswer(BaseModel):
#     psychiatrist: str = Field(description="final answer from the psychiatrist")
#     tribunal_chair: str = Field(description="final answer from the tribunal_chair")


# parallel_search = ParallelAgent(
#     name="ParallelSearch",
#     sub_agents=[
#         psychiatrist,
#         tribunal_chair
#     ],
#     description="Based on the chat provide your response if it is your turn"
# )

# tribunal_hearing_answer = Agent(
#     name="tribunal_hearing_answer",
#     model="gemini-2.5-flash",
#     description="provide a final answer",
#     instruction="",
#     output_key="tribunal_hearing_next_speaker"
# )

# tribunal_hearing_sequence = SequentialAgent(
#     name="TravelPlanningSystem",
#     sub_agents=[
#         tribunal_hearing_coordinator,
#         parallel_search,
#         tribunal_hearing_answer,    
#     ],
#     description=""
# )

# # MUST be named root_agent for ADK discovery
# root_agent = tribunal_hearing_sequence

from google.adk.agents import Agent, ParallelAgent, SequentialAgent
from .sub_agents.psychiatrist.agent import psychiatrist
from .sub_agents.tribunal_chair.agent import tribunal_chair
from .sub_agents.patient.agent import patient
from .sub_agents.tribunal_hearing_coordinator.agent import tribunal_hearing_coordinator
from pydantic import BaseModel, Field 

class FinalAnswer(BaseModel):
    speaker: str = Field(description="who is speaking: tribunal_chair, psychiatrist, or patient")
    message: str = Field(description="the message from the speaker")


parallel_search = ParallelAgent(
    name="ParallelSearch",
    sub_agents=[
        tribunal_chair,
        psychiatrist,
        patient
    ],
    description="All three agents receive the conversation state and next_speaker decision. Each agent determines if it's their turn to speak based on the coordinator's decision. Only the designated speaker provides a response; others remain silent."
)

# tribunal_hearing_answer = Agent(
#     name="tribunal_hearing_answer",
#     model="gemini-2.0-flash",
#     description="Formats the final response from the tribunal hearing by identifying which agent spoke and their message",
#     instruction="""
# You receive responses from three agents: tribunal_chair, psychiatrist, and patient.

# Your task is to:
# 1. Identify which agent provided a substantive response (not silent/empty)
# 2. Extract their message
# 3. Format the output as a structured response

# The coordinator has already decided who should speak. One agent will have provided a message, while the others will have remained silent.

# Output format:
# - speaker: The name of the agent who spoke (tribunal_chair, psychiatrist, or patient)
# - message: The complete message from that speaker

# If somehow multiple agents spoke (error case), prioritize in this order: tribunal_chair > psychiatrist > patient

# If no agent spoke (error case), output:
# - speaker: "tribunal_chair"
# - message: "I apologize, there was a technical issue. Could you please repeat that?"
# """,
#     output_schema=FinalAnswer,
#     output_key="tribunal_hearing_response"
# )

tribunal_hearing_answer = Agent(
    name="tribunal_hearing_answer",
    model="gemini-2.0-flash",
    description="Formats the final response from the tribunal hearing by identifying which agent spoke and their message",
    instruction="""
You receive responses from three agents: tribunal_chair, psychiatrist, and patient.

Your task is to:
1. Identify which agent provided a substantive response (not silent/empty)
2. Extract their message
3. Format the output as a structured response

The coordinator has already decided who should speak. One agent will have provided a message, while the others will have remained silent.

Output format:
- speaker: The name of the agent who spoke (tribunal_chair, psychiatrist, or patient)
- message: The complete message from that speaker

SPECIAL CASE - Patient placeholder:
If the patient agent spoke and provided a placeholder message (indicating real patient input is needed), output:
- speaker: "patient"
- message: "PATIENT INPUT REQUIRED: Waiting for Carlo Rossi to respond..."

If somehow multiple agents spoke (error case), prioritize in this order: tribunal_chair > psychiatrist > patient

If no agent spoke (error case), output:
- speaker: "tribunal_chair"
- message: "I apologize, there was a technical issue. Could you please repeat that?"
""",
    output_schema=FinalAnswer,
    output_key="tribunal_hearing_response"
)

root_agent = SequentialAgent(
    name="TribunalHearing01",
    sub_agents=[
        tribunal_hearing_coordinator,
        parallel_search,
        tribunal_hearing_answer,    
    ],
    description="Orchestrates a Mental Health Tribunal hearing by: (1) analyzing conversation history to determine who should speak next, (2) allowing all agents to see the decision and respond accordingly, (3) formatting the final output from the designated speaker"
)

# root_agent = tribunal_hearing_sequence