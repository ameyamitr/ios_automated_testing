from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

def create_executor_agent(tools):
    # print("creating Executor for the tool")
    return Agent(
        model=LiteLlm(model="openai/gpt-4o"),
        name="executor_agent",
        instruction="Analyze the Image as per the user instructions",
        tools=tools
    )
