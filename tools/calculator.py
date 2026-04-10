from langchain_core.tools import tool

@tool
def calculator(expression: str) -> str:
    """Evaluates a mathematical expression."""
    try:
        # Warning: eval is dangerous in production, but used here for simple demonstration
        return str(eval(expression))
    except Exception as e:
        return f"Error evaluating expression: {str(e)}"
