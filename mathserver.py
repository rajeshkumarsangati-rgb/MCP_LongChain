from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Math")

@mcp.tool()
def add(a:int,b:int)->int:
    """Add two numbers"""
    return a+b

@mcp.tool()
def mul(a:int,b:int)->int:
    """mltiply two numbers"""
    return a*b

#The transport=stdio argument tells you to do
# Use standard input/output (stdin and stdout) to recieve and respond to toll calls
if __name__ == "__main__":
    mcp.run(transport="stdio")

    