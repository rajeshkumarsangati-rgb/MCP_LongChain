import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()


async def main():
    sys.stdout.reconfigure(encoding="utf-8")
    client = MultiServerMCPClient(
        {
            "math": {
                "command": sys.executable,
                "args": [str(Path(__file__).with_name("mathserver.py"))],
                "transport": "stdio",
            },
            "weather": {
                "url": "http://127.0.0.1:8000/mcp",
                "transport": "streamable_http",
            },
        }
    )

    tools = await client.get_tools()
    model = ChatGroq(model="openai/gpt-oss-20b")
    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=(
            "For current weather questions, call get_weather for the requested "
            "location and base your answer on the tool result."
        ),
    )
    math_response = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "what is (3+5)*12?"}]}
    )
    print("math_response", math_response["messages"][-1].content)
    weather_res = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "How is weather in California"}]}
    )
    print("weather_response", weather_res["messages"][-1].content)


asyncio.run(main())
