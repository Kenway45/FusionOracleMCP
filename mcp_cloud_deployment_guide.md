# Deploying Your MCP Server to the Cloud

To use your Oracle Fusion MCP Server from anywhere, you need to transition it from running locally (communicating via your terminal's `stdio`) to running on a web server in the cloud (communicating via `SSE` - Server Sent Events).

Here is the complete step-by-step process:

## Step 1: Update the Server Transport
By default, `mcp.run()` uses `stdio` (Standard Input/Output) which requires Claude to run the python file locally.
To run it on a cloud server, update the bottom of your `mcp_server.py` to use `sse`:

```python
if __name__ == "__main__":
    # Change from mcp.run() to SSE transport
    mcp.run(transport="sse", host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
```

## Step 2: Containerize the App (Docker)
I have created a `Dockerfile` in your `FusionOralceMCP` directory. This tells cloud providers how to build and run your environment.
Make sure your directory contains:
- `Dockerfile` (already created)
- `mcp_server.py`
- `requirements.txt`
- `*.csv` files

## Step 3: Deploy to a Cloud Provider
You can host this for free or very cheap on platforms like **Render**, **Railway**, or **Heroku**.
1. Push your folder to a GitHub repository.
2. Log into a service like [Render.com](https://render.com) and create a new **Web Service**.
3. Connect your GitHub repository.
4. Render will automatically detect the `Dockerfile` and build it.
5. **IMPORTANT**: In your cloud provider's dashboard, add the Environment Variables:
   - `FUSION_INSTANCE_URL` = `https://your-instance.fa.ocs.oraclecloud.com` (If different from default)
   - `FUSION_USERNAME` = `your_username`
   - `FUSION_PASSWORD` = `your_password`
6. Once deployed, Render will give you a public URL (e.g., `https://oracle-mcp-app.onrender.com`).

## Step 4: Connecting Claude to the Cloud Server

Claude Desktop natively expects to launch a local process (`command` and `args`). To connect it to your new shiny cloud URL, you need a tiny "bridge" script on your laptop that Claude can run.

On your laptop, you can use the official `@modelcontextprotocol/client-sse` or similar proxy in your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "oracle-fusion-cloud": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/sse-client",
        "https://oracle-mcp-app.onrender.com/sse"
      ]
    }
  }
}
```
*(Note: Ensure you append `/sse` to your cloud URL, as FastMCP uses that suffix for connections!)*

Once this is running, you can connect from any laptop by just adding those 10 lines of JSON to Claude's config, since the server itself (and its credentials) safely live in the remote cloud framework!
