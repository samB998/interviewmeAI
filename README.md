# MCP-Based Personal AI Assistant (Python)

This repository contains a custom Model Context Protocol (MCP) server and a Gradio-based AI assistant for interacting with Sam’s professional profile and tools.

The project provides:

A custom MCP server exposing tools to answer profile-related questions grounded in a résumé summary and LinkedIn PDF

A Gradio chat interface that orchestrates multiple MCP tools

Safe, simulated networking utilities (ping and nmap-style output)

Browser control to open real URLs on the host machine

Secure contact routing that forwards phone numbers via Pushover notifications

Strict routing and security rules to prevent ungrounded or unsafe responses

The assistant is designed to:

Answer questions about Sam’s background, skills, education, and experience using provided documents only

Delegate actions through MCP tools instead of direct responses

Enforce ethical and defensive cybersecurity guidance

Act as a controlled, extensible AI assistant framework using MCP

Built with Python, Gradio, OpenAI models, and the Model Context Protocol.
