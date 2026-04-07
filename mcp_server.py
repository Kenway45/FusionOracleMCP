#!/usr/bin/env python3
"""
MCP Server for Oracle Fusion Applications
Dynamically maps CSV endpoint data to MCP tools
"""

import os
import pandas as pd
import httpx
import logging
import base64
from typing import Dict, List, Optional, Any
import json
from mcp.server.fastmcp import FastMCP

# Use the directory of this script as base path
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_PATH, "mcp_server.log")

# Configure logging
# If running over SSE (e.g. Render/OCI), we log to stdout to be captured by container logs
if os.getenv("MCP_TRANSPORT") == "sse":
    logging.basicConfig(level=logging.INFO, 
                        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
else:
    # Use file logging to avoid polluting stdout (which breaks stdio MCP)
    logging.basicConfig(level=logging.INFO, filename=LOG_FILE, 
                        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize FastMCP app
# Do not pass host/port directly to constructor to avoid TypeError in certain SDK versions
mcp = FastMCP("Oracle Fusion MCP Server")

# Configuration for Oracle Fusion instance
# Pull the instance URL from environment for cloud deployments, fallback to default
FUSION_INSTANCE_URL = os.getenv("FUSION_INSTANCE_URL", "https://fa-etqo-dev7-saasfaprod1.fa.ocs.oraclecloud.com")
# These should be set as environment variables in production mapping to the user's auth
FUSION_USERNAME = os.getenv("FUSION_USERNAME", "")
FUSION_PASSWORD = os.getenv("FUSION_PASSWORD", "")

# Global variables to store endpoint data
endpoint_data: List[Dict[str, Any]] = []
module_endpoints: Dict[str, List[Dict[str, Any]]] = {}

# CSV files to load
CSV_FILES = [
    "oracle_endpoints_Common.csv",
    "oracle_endpoints_Fin.csv",
    "oracle_endpoints_HCM.csv",
    "oracle_endpoints_PJM.csv",
    "oracle_endpoints_Procurement.csv",
    "oracle_endpoints_Sales.csv",
    "oracle_endpoints_scm.csv"
]

def load_csv_data():
    """Load all CSV files and parse endpoint data"""
    global endpoint_data, module_endpoints

    endpoint_data = []
    module_endpoints = {}

    for csv_file in CSV_FILES:
        file_path = os.path.join(BASE_PATH, csv_file)
        try:
            if os.path.exists(file_path):
                df = pd.read_csv(file_path)
                # Clean column names
                df.columns = df.columns.str.strip()

                # Convert DataFrame to list of dictionaries
                records = df.to_dict('records')

                for record in records:
                    # Clean the data
                    cleaned_record = {
                        'module': str(record.get('module', '')).strip(),
                        'method': str(record.get('method', '')).strip().upper(),
                        'endpoint': str(record.get('endpoint', '')).strip(),
                        'description': str(record.get('description', '')).strip()
                    }

                    # Skip empty or invalid entries
                    if cleaned_record['endpoint'] and cleaned_record['method']:
                        endpoint_data.append(cleaned_record)

                        # Group by module for easier lookup
                        module = cleaned_record['module']
                        if module not in module_endpoints:
                            module_endpoints[module] = []
                        module_endpoints[module].append(cleaned_record)

                logger.info(f"Loaded {len(records)} endpoints from {csv_file}")
            else:
                logger.warning(f"CSV file not found: {file_path}")
        except Exception as e:
            logger.error(f"Error loading {csv_file}: {str(e)}")

    logger.info(f"Total endpoints loaded: {len(endpoint_data)}")

# Load the data right away
load_csv_data()

def get_basic_auth_header() -> Dict[str, str]:
    """Generate Basic Auth header if credentials are available"""
    if FUSION_USERNAME and FUSION_PASSWORD:
        credentials = f"{FUSION_USERNAME}:{FUSION_PASSWORD}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        return {"Authorization": f"Basic {encoded_credentials}"}
    return {}

@mcp.tool()
def get_modules() -> str:
    """Get all available Oracle Fusion modules"""
    return json.dumps({
        "modules": list(module_endpoints.keys()),
        "count": len(module_endpoints),
        "module_details": {
            module: len(endpoints) for module, endpoints in module_endpoints.items()
        }
    })

@mcp.tool()
def get_module_endpoints(module_name: str) -> str:
    """Get endpoints for a specific module"""
    if module_name not in module_endpoints:
        return json.dumps({"error": f"Module '{module_name}' not found. Available modules: {list(module_endpoints.keys())}"})

    return json.dumps({
        "module": module_name,
        "endpoints": module_endpoints[module_name],
        "count": len(module_endpoints[module_name])
    })

@mcp.tool()
def search_fusion_endpoints(query: str) -> str:
    """Search for fusion endpoints by path or description"""
    query_lower = query.lower()
    results = []
    
    for ep in endpoint_data:
        if query_lower in ep['endpoint'].lower() or query_lower in ep['description'].lower():
            results.append(ep)
            if len(results) >= 50:
                break # limit results
                
    return json.dumps({
        "query": query,
        "results": results,
        "count": len(results),
        "note": "Results limited to 50" if len(results) >= 50 else ""
    })

@mcp.tool()
async def execute_fusion_request(method: str, path: str, params: str = "{}", body: str = "{}") -> str:
    """
    Main tool that forwards requests to actual Fusion endpoints.
    Params and body should be JSON strings (e.g. '{"key": "value"}')
    """
    method = method.upper()
    
    try:
        query_params = json.loads(params) if params else {}
        json_body = json.loads(body) if body else {}
    except Exception as e:
        return json.dumps({"error": f"Invalid JSON provided in params or body: {str(e)}"})

    if not path.startswith("/"):
        path = "/" + path

    # Check if we have Fusion credentials configured
    if not FUSION_USERNAME or not FUSION_PASSWORD:
        return json.dumps({
            "error": "Credentials missing",
            "message": "FUSION_USERNAME and FUSION_PASSWORD environment variables are required.",
            "dry_run": {
                "target_url": FUSION_INSTANCE_URL + path,
                "method": method,
                "params": query_params,
                "body": json_body
            }
        })

    try:
        target_url = FUSION_INSTANCE_URL + path
        headers = {}
        headers.update(get_basic_auth_header())
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=method,
                url=target_url,
                headers=headers,
                params=query_params,
                json=json_body if method in ["POST", "PUT", "PATCH"] else None,
                follow_redirects=True
            )

        try:
            response_data = response.json()
        except:
            response_data = response.text

        return json.dumps({
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "data": response_data
        })
    except Exception as e:
        return json.dumps({
            "error": f"Failed to execute request: {str(e)}"
        })

# Expose the ASGI app for production uvicorn usage (cloud/Docker).
# uvicorn imports this directly via: uvicorn mcp_server:app --host 0.0.0.0 --port $PORT
# This completely bypasses FastMCP's internal runner so we have 100% control over binding.
app = mcp.sse_app()

if __name__ == "__main__":
    # Local Claude Desktop: use stdio transport (no network needed)
    if os.getenv("MCP_TRANSPORT") != "sse":
        mcp.run()
    else:
        # Fallback: run via uvicorn programmatically if called directly in SSE mode
        import uvicorn
        port = int(os.getenv("PORT", "8000"))
        logger.info(f"Starting MCP Server over SSE on 0.0.0.0:{port}")
        uvicorn.run(app, host="0.0.0.0", port=port)