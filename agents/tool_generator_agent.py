from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

async def generate_tool_code(prompt: str) -> str:
    agent = Agent(
        model=LiteLlm(model="openai/gpt-4o"),
        name="tool_generator_agent",
        instruction="Generate Python tool functions from user requirements or error feedback.",
        tools=[]
    )

    session_service = InMemorySessionService()
    await session_service.create_session(app_name="tool_generator", user_id="user1234", session_id="toolgen001")

    runner = Runner(agent=agent, app_name="tool_generator", session_service=session_service)
    content = types.Content(role='user', parts=[types.Part(text=prompt)])
    events = runner.run(user_id="user1234", session_id="toolgen001", new_message=content)

    for event in events:
        if event.is_final_response():
            return event.content.parts[0].text
