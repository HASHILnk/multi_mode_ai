"""
MCP Client module for GitHub Copilot MCP Server integration.
Provides tools to interact with the GitHub MCP server.
"""

import os
import sys
import json
import requests
from langchain_core.tools import tool
from dotenv import load_dotenv

load_dotenv()

# MCP Server Configuration
MCP_URL = "https://api.githubcopilot.com/mcp/"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

def get_mcp_headers():
    """Generate headers for MCP server requests."""
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json"
    }

def call_mcp_method(method: str, params: dict = None):
    """
    Call a method on the GitHub MCP server.
    
    Args:
        method: The RPC method name
        params: Parameters for the method
        
    Returns:
        The result from the MCP server
    """
    if not GITHUB_TOKEN:
        error_msg = "GITHUB_TOKEN not configured in .env"
        print(f"[MCP ERROR] {error_msg}", file=sys.stderr)
        return {"error": error_msg}
    
    body = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params or {},
        "id": 1
    }
    
    print(f"[MCP DEBUG] Calling method: {method} with params: {params}", file=sys.stderr)
    
    try:
        response = requests.post(
            MCP_URL,
            headers=get_mcp_headers(),
            json=body,
            timeout=10
        )
        
        print(f"[MCP DEBUG] Response status: {response.status_code}", file=sys.stderr)
        print(f"[MCP DEBUG] Response body: {response.text[:500]}", file=sys.stderr)  # First 500 chars
        
        # Parse the SSE response
        if response.status_code == 200:
            content = response.text
            # Extract JSON from the event stream
            try:
                if "data:" in content:
                    # Find the JSON part after "data: "
                    lines = content.split("\n")
                    for line in lines:
                        if line.startswith("data:"):
                            json_str = line[5:].strip()  # Remove "data:" prefix
                            result = json.loads(json_str)
                            print(f"[MCP DEBUG] Parsed result: {str(result)[:500]}", file=sys.stderr)
                            return result
                    return {"error": "No data field found in response"}
                return {"error": "Invalid response format - no 'data:' field"}
            except json.JSONDecodeError as je:
                error_msg = f"JSON parse error: {str(je)}"
                print(f"[MCP ERROR] {error_msg}", file=sys.stderr)
                return {"error": error_msg}
        else:
            error_msg = f"Server returned {response.status_code}: {response.text}"
            print(f"[MCP ERROR] {error_msg}", file=sys.stderr)
            return {"error": error_msg}
            
    except Exception as e:
        error_msg = f"MCP call failed: {str(e)}"
        print(f"[MCP ERROR] {error_msg}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        return {"error": error_msg}

@tool
def query_mcp_resources(query: str) -> str:
    """
    Query the GitHub MCP server for resources.
    Use this to access GitHub-related resources and data.
    """
    result = call_mcp_method("resources/list", {})
    
    if "error" in result:
        return f"Error querying MCP resources: {result['error']}"
    
    tools_info = result.get("result", {}).get("resources", [])
    if not tools_info:
        return "No resources available from MCP server"
    
    return str(tools_info)

@tool
def list_mcp_tools() -> str:
    """
    List available tools from the GitHub MCP server.
    Use this to discover what tools are available.
    """
    result = call_mcp_method("tools/list", {})
    
    if "error" in result:
        return f"Error listing tools: {result['error']}"
    
    tools_info = result.get("result", {}).get("tools", [])
    if not tools_info:
        return "No tools available from MCP server"
    
    formatted = "\n".join([
        f"- {tool.get('name')}: {tool.get('description')}"
        for tool in tools_info
    ])
    return f"Available MCP Tools:\n{formatted}"

@tool
def call_mcp_tool(tool_name: str, arguments: str) -> str:
    """
    Call a specific tool from the GitHub MCP server.
    
    Args:
        tool_name: Name of the tool to call
        arguments: JSON string of arguments for the tool
        
    Returns:
        Result from the MCP tool
    """
    try:
        args_dict = json.loads(arguments)
    except:
        return f"Error: arguments must be valid JSON"
    
    result = call_mcp_method("tools/call", {
        "name": tool_name,
        "arguments": args_dict
    })
    
    if "error" in result:
        return f"Error calling MCP tool: {result['error']}"
    
    return str(result.get("result", result))

@tool
def list_my_github_repositories() -> str:
    """
    List the authenticated user's GitHub repositories via the MCP server.
    Uses get_me to determine the current user and searches that user's repositories.
    """
    me_result = call_mcp_method("tools/call", {"name": "get_me", "arguments": {}})
    if "error" in me_result:
        return f"Error getting GitHub user info: {me_result['error']}"

    content = me_result.get("result", {}).get("content", [])
    if not content:
        return "Error: no user info returned from GitHub MCP server."

    try:
        user_json = json.loads(content[0]["text"])
        login = user_json.get("login")
    except Exception as e:
        return f"Error parsing GitHub user info: {str(e)}"

    if not login:
        return "Error: GitHub login not found in user info."

    search_result = call_mcp_method("tools/call", {
        "name": "search_repositories",
        "arguments": {
            "query": f"user:{login}",
            "perPage": 50,
            "minimal_output": True
        }
    })

    if "error" in search_result:
        return f"Error listing repositories: {search_result['error']}"

    content = search_result.get("result", {}).get("content", [])
    if not content:
        return "No repositories found for your GitHub account."

    try:
        repos_json = json.loads(content[0]["text"])
    except Exception as e:
        return f"Error parsing repository list: {str(e)}"

    items = repos_json.get("items", [])
    if not items:
        return "No repositories found for your GitHub account."

    formatted = []
    for repo in items[:20]:
        name = repo.get("full_name") or repo.get("name")
        desc = repo.get("description") or "No description"
        url = repo.get("html_url")
        formatted.append(f"- {name}: {desc} ({url})")

    total = repos_json.get("total_count", len(items))
    suffix = f"\nShowing {len(items[:20])} of {total} repositories." if total > len(items[:20]) else ""
    return "Your GitHub repositories:\n" + "\n".join(formatted) + suffix

@tool
def get_mcp_server_info() -> str:
    """
    Get information about the GitHub MCP server.
    Use this to check server status and capabilities.
    """
    result = call_mcp_method("initialize", {})
    
    if "error" in result:
        return f"Error getting server info: {result['error']}"
    
    server_info = result.get("result", {})
    capabilities = server_info.get("capabilities", {})
    protocol = server_info.get("protocolVersion", "unknown")
    
    return f"""GitHub MCP Server Info:
- Protocol Version: {protocol}
- Capabilities: {list(capabilities.keys())}
- Server: {server_info.get('serverInfo', {}).get('name', 'unknown')}"""
