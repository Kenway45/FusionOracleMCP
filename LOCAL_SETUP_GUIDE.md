# Local Setup Guide (PC to PC Transfer)

If you are abandoning the cloud deployment and simply want to ZIP this entire folder, email it, and run it locally on a different computer, follow these exact steps on the **new** computer.

## Step 1: Extract the Folder
1. Download the ZIP file from your email.
2. Extract the folder into a permanent location. (For example: `Desktop/FusionOralceMCP` or `Documents/FusionOralceMCP`).
3. Make sure the hidden `.env` file successfully transferred over! Inside the folder, there should be a `.env` file containing your `FUSION_USERNAME` and `FUSION_PASSWORD`.

## Step 2: Install Prerequisites
The new computer needs to be able to run Python packages.
1. Ensure **Python 3** is installed on the new computer.
2. Ensure **uv** is installed (since the config uses it). You can install it on the new machine by opening a terminal/command prompt and running:
   - On Mac: `brew install uv`
   - On Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

## Step 3: Configure Claude Desktop on the New PC
You must point the new Claude application to where you saved the unzipped folder.

1. Open Claude's configuration file on the new machine:
   - **On Mac:** `~/Library/Application Support/Claude/claude_desktop_config.json`
   - **On Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

2. Copy and paste the JSON block below into that config file. 
3. **CRITICAL:** You must replace `/PATH/TO/YOUR/UNZIPPED/FOLDER/...` with the actual absolute path to where you saved the `mcp_server.py` file on the new computer!

```json
{
  "mcpServers": {
    "oracle-fusion-mcp": {
      "command": "uv",
      "args": [
        "run",
        "--with", "mcp[cli]",
        "--with", "pandas",
        "--with", "httpx",
        "/PATH/TO/YOUR/UNZIPPED/FOLDER/FusionOralceMCP/mcp_server.py"
      ],
      "env": {
        "FUSION_USERNAME": "anantha.rangarajan",
        "FUSION_PASSWORD": "welcome123"
      }
    }
  }
}
```

## Step 4: Restart Claude
Completely quit Claude Desktop and open it again. You will see the `⛓️` connector icon, meaning the Oracle Fusion MCP is now running locally on the new machine!
