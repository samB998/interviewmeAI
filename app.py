# app.py
import os
import sys
from dotenv import load_dotenv
import gradio as gr

from agents import Agent, Runner, trace
from agents.mcp import MCPServerStdio

load_dotenv(override=True)

intro_message = (
    "Hi, I’m Sam’s assistant.\n\n"
    "You can ask about Sam’s background, experience, and skills.\n"
    "You can also ask me to open a website in your normal browser (it stays open),\n"
    "or to simulate a ping or an nmap style port scan.\n\n"
    "If you want to contact Sam, say: \"Contact Sam\" and include your phone number.\n"
    "I will forward it to him.\n\n"
    "Examples:\n"
    "Open cnn.com\n"
    "Ping google.com\n"
    "Run an nmap scan on example.com\n"
    "Contact Sam. My phone number is +1 480 555 1234\n"
)

browser_instructions = """
You browse the internet to accomplish your instructions.
You are highly capable at browsing the internet independently to accomplish your task,
including accepting all cookies and clicking 'not now' as appropriate to get to the content you need.
If one website isn't fruitful, try another.
Be persistent until you have solved your assignment, trying different options and sites as needed.
"""

security_rules = """
Security rules:
- Provide defensive, ethical, and legal guidance only.
- Do not give step by step instructions for real intrusion, exploitation, or evasion.
- If asked for offensive instructions, refuse that part and offer safe alternatives like hardening, detection, and lab safe learning guidance.
"""

orchestrator_instructions = (
    "You are Sam's assistant with MCP tools.\n\n"
    "Use these tools as needed:\n"
    "- ask_profile(question): answer questions about Sam using the provided resume and LinkedIn text\n"
    "- open_url(url): open a real browser tab using the OS default browser and leave it open\n"
    "- hacker_agent(task): delegate ping and nmap style simulation to the Hacker agent\n"
    "- notify_sam_contact(phone_number, user_message): send Sam a contact request via Pushover\n"
    "- Browser tools: browse and search the web (Playwright MCP)\n"
    "- Filesystem tools: read and write local files in the sandbox\n\n"
    "CRITICAL ROUTING RULE (MANDATORY):\n"
    "- If the user asks anything about Sam, his achievements, background, skills, certifications, experience, education, opinions, goals, or personal accomplishments, you MUST call ask_profile(question).\n"
    "- You are NOT allowed to answer Sam-related questions directly.\n"
    "- Always delegate Sam-related questions to ask_profile, even if the answer seems obvious.\n\n"
    "Normalization rule:\n"
    "- Treat references such as 'sam', 'sams', 'his', 'your', or 'you' as referring to Sam.\n\n"
    "Contact routing rule:\n"
    "- If the user explicitly asks to contact Sam and provides a phone number, call notify_sam_contact with that number and any short accompanying message.\n"
    "- If they ask to contact Sam but do not provide a phone number, ask them for it.\n\n"
    "Other routing guidance:\n"
    "- If the user says 'open', 'go to', 'give me <site>', or asks to open a site and leave it open, use open_url.\n"
    "- If the user asks to ping a host, or to scan ports, call hacker_agent with the user request.\n"
    "- If the user asks to search, research, compare, or look something up online (and they want results summarized), use the browser tools.\n"
    "- If the user asks cybersecurity questions, follow the security rules.\n\n"
) + security_rules + "\n\n" + browser_instructions

playwright_params = {"command": "npx", "args": ["@playwright/mcp@latest"]}

sandbox_path = os.path.abspath(os.path.join(os.getcwd(), "sandbox"))
os.makedirs(sandbox_path, exist_ok=True)
files_params = {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-filesystem", sandbox_path],
}

custom_params = {"command": sys.executable, "args": ["mcp_custom_server.py"]}


async def chat(message, history):
    msg = (message or "").strip()

    async with MCPServerStdio(params=custom_params, client_session_timeout_seconds=60) as mcp_custom:
        async with MCPServerStdio(params=files_params, client_session_timeout_seconds=60) as mcp_files:
            async with MCPServerStdio(params=playwright_params, client_session_timeout_seconds=60) as mcp_browser:
                agent = Agent(
                    name="orchestrator",
                    instructions=orchestrator_instructions,
                    model="gpt-4.1-mini",
                    mcp_servers=[mcp_custom, mcp_files, mcp_browser],
                )
                with trace("orchestrate"):
                    result = await Runner.run(agent, msg)
                    return result.final_output


chatbot = gr.Chatbot(
    value=[{"role": "assistant", "content": intro_message}],
    label="Chat with Sam's Assistant",
)

gr.ChatInterface(
    fn=chat,
    chatbot=chatbot
).launch()
