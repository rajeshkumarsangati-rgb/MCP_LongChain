import os
from typing import Literal, NotRequired
from dotenv import load_dotenv
load_dotenv()

os.environ["GROQ_API_KEY"]=os.getenv("GROQ_API_KEY")

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_tavily import TavilySearch as TavilySearchResults

from langgraph.graph import StateGraph, END, MessagesState
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

class AgentState(MessagesState):
    next_agent: NotRequired[str]

@tool
def search_web(query: str) -> str:
    """Search the web for information."""
    search = TavilySearchResults(max_results=3)
    results = search.invoke({"query": query})
    return str(results)

@tool
def write_summary(content:str)->str:
    """write a summary of provided content"""
    #simple summary generation
    summary = f"summary of findings:\n\n {content[:500]}..."
    return summary

llm = ChatGroq(model="openai/gpt-oss-20b")

def research_agent(state: AgentState):
    messages=state["messages"]

    system_msg = SystemMessage(
        content=(
            "You are a research assistant. Use the search_web tool to find "
            "information about the user's request."
        )
    )

    research_llm=llm.bind_tools([search_web])
    response=research_llm.invoke([system_msg] + messages)
    return {
        "messages":[response],
        "next_agent":"writer"
    }

def writer_agent(state: AgentState):
    messages=state["messages"]

    system_msg = SystemMessage(
        content=(
            "You are a writing assistant. Summarize the research findings "
            "from the previous messages clearly and accurately."
        )
    )

    #research_llm=llm.bind_tools([writer_agent])
    response=llm.invoke([system_msg] + messages)
    return {
        "messages":[response],
        "next_agent":"end"
    }


def execute_tools(state: AgentState):
    """Execute pending tool calls from the latest assistant message."""
    messages = state["messages"]
    last_message = messages[-1]

    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        tool_node = ToolNode([search_web, write_summary])
        return tool_node.invoke(state)

    return state


def route_after_research(
    state: AgentState,
) -> Literal["execute_tools", "writer"]:
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "execute_tools"
    return "writer"


# Build Graph
workflow = StateGraph(AgentState)

workflow.add_node("researcher", research_agent)
workflow.add_node("writer", writer_agent)
workflow.add_node("execute_tools", execute_tools)

workflow.set_entry_point("researcher")
workflow.add_conditional_edges("researcher", route_after_research)
workflow.add_edge("execute_tools", "researcher")
workflow.add_edge("writer", END)
final_workflow = workflow.compile()

if __name__ == "__main__":
    result = final_workflow.invoke(
        {"messages": [HumanMessage(content="Research on use case of Agentic AI")]}
    )
    print(result["messages"][-1].content)