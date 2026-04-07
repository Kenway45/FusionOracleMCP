#!/usr/bin/env python3
"""
Script to enhance Oracle Fusion CSV endpoint files with proper module names and descriptions
"""

import pandas as pd
import os
import re

def extract_module_from_endpoint(endpoint):
    """Extract module name from endpoint path"""
    # Common patterns in Oracle Fusion REST APIs
    if '/hcmRestApi/' in endpoint:
        return 'Human Capital Management (HCM)'
    elif '/crmRestApi/' in endpoint:
        return 'Customer Relationship Management (CRM)'
    elif '/fscmRestApi/' in endpoint:
        # Further refine FSCM modules
        if '/inventory' in endpoint.lower() or '/item' in endpoint.lower():
            return 'Inventory Management'
        elif '/procurement' in endpoint.lower() or '/purchasing' in endpoint.lower() or '/supplier' in endpoint.lower():
            return 'Procurement'
        elif '/project' in endpoint.lower() or '/costing' in endpoint.lower():
            return 'Project Management'
        elif '/order' in endpoint.lower() or '/fulfillment' in endpoint.lower():
            return 'Order Management'
        elif '/cost' in endpoint.lower() or '/expense' in endpoint.lower():
            return 'Cost Management'
        elif '/ledger' in endpoint.lower() or '/journal' in endpoint.lower() or '/payment' in endpoint.lower() or '/invoice' in endpoint.lower():
            return 'Financials'
        elif '/sales' in endpoint.lower() or '/quote' in endpoint.lower():
            return 'Sales'
        elif '/marketing' in endpoint.lower():
            return 'Marketing'
        elif '/service' in endpoint.lower():
            return 'Service'
        else:
            return 'Financial Supply Chain Management (FSCM)'
    else:
        return 'General/Unknown Module'

def generate_description(method, endpoint, module):
    """Generate meaningful description based on endpoint pattern"""
    # Clean endpoint for analysis
    clean_endpoint = endpoint.lower()

    # Remove path parameters and version info for better matching
    clean_endpoint = re.sub(r'/{[^}]+}', '', clean_endpoint)
    clean_endpoint = re.sub(r'/resources/[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+/', '/', clean_endpoint)

    # Extract resource name (last part of path)
    parts = [p for p in clean_endpoint.split('/') if p]
    if not parts:
        return f"{method} operation on {module} resource"

    resource = parts[-1] if parts else "unknown"

    # Generate description based on HTTP method and resource patterns
    descriptions = {
        'GET': {
            'default': f"Retrieve {resource} information",
            'list': f"Get list of {resource}",
            'search': f"Search for {resource}",
            'count': f"Get count of {resource}",
            'lov': f"Get list of values for {resource}",
            'attachment': f"Retrieve attachment for {resource}",
            'preview': f"Get preview of {resource}",
            'template': f"Get template for {resource}",
            'report': f"Generate report for {resource}"
        },
        'POST': {
            'default': f"Create new {resource}",
            'create': f"Create {resource}",
            'import': f"Import {resource}",
            'upload': f"Upload {resource}",
            'approve': f"Approve {resource}",
            'submit': f"Submit {resource}",
            'action': f"Perform action on {resource}",
            'process': f"Process {resource}",
            'validate': f"Validate {resource}",
            'calculate': f"Calculate {resource}",
            'estimate': f"Estimate {resource}",
            'copy': f"Copy {resource}",
            'duplicate': f"Duplicate {resource}"
        },
        'PUT': {
            'default': f"Update {resource}",
            'update': f"Update {resource}",
            'modify': f"Modify {resource}",
            'edit': f"Edit {resource}",
            'replace': f"Replace {resource}"
        },
        'PATCH': {
            'default': f"Partially update {resource}",
            'patch': f"Apply partial changes to {resource}"
        },
        'DELETE': {
            'default': f"Delete {resource}",
            'remove': f"Remove {resource}",
            'delete': f"Delete {resource}",
            'purge': f"Purge {resource}"
        }
    }

    method_desc = descriptions.get(method, {}).get('default', f"{method} operation on {resource}")

    # Check for specific patterns in resource name
    resource_lower = resource.lower()
    for pattern, desc in descriptions.get(method, {}).items():
        if pattern in resource_lower and pattern != 'default':
            method_desc = desc
            break

    # Add module context
    return f"{method_desc} in {module} module"

def process_csv_file(filename):
    """Process a single CSV file to enhance module and description"""
    print(f"Processing {filename}...")

    # Read CSV
    df = pd.read_csv(filename)

    # Clean column names
    df.columns = df.columns.str.strip()

    # Track changes
    changes_made = 0

    for idx, row in df.iterrows():
        original_module = str(row.get('module', '')).strip()
        original_desc = str(row.get('description', '')).strip()
        method = str(row.get('method', '')).strip().upper()
        endpoint = str(row.get('endpoint', '')).strip()

        # Update module if it's generic or empty
        if original_module in ['', 'General/Unknown Module'] or not original_module:
            new_module = extract_module_from_endpoint(endpoint)
            if new_module != original_module:
                df.at[idx, 'module'] = new_module
                changes_made += 1

        # Update description if it's generic or empty
        if original_desc in ['', 'No description', 'no description', 'No Description'] or not original_desc:
            module_for_desc = df.at[idx, 'module']  # Use potentially updated module
            new_description = generate_description(method, endpoint, module_for_desc)
            if new_description != original_desc:
                df.at[idx, 'description'] = new_description
                changes_made += 1

    # Save enhanced CSV
    df.to_csv(filename, index=False)
    print(f"  -> Made {changes_made} enhancements to {filename}")
    return changes_made

def main():
    """Main function to process all CSV files"""
    print("Starting CSV enhancement process...")

    csv_files = [
        "oracle_endpoints_Common.csv",
        "oracle_endpoints_Fin.csv",
        "oracle_endpoints_HCM.csv",
        "oracle_endpoints_PJM.csv",
        "oracle_endpoints_Procurement.csv",
        "oracle_endpoints_Sales.csv",
        "oracle_endpoints_scm.csv"
    ]

    total_changes = 0

    for csv_file in csv_files:
        filepath = os.path.join("/Users/dharun/Desktop/FusionOralceMCP", csv_file)
        if os.path.exists(filepath):
            changes = process_csv_file(filepath)
            total_changes += changes
        else:
            print(f"Warning: {csv_file} not found")

    print(f"\nEnhancement complete! Total changes made: {total_changes}")

    # Show sample of enhanced data
    print("\nSample of enhanced data from Common.csv:")
    df_sample = pd.read_csv("/Users/dharun/Desktop/FusionOralceMCP/oracle_endpoints_Common.csv")
    print(df_sample[['module', 'method', 'endpoint', 'description']].head(10))

if __name__ == "__main__":
    main()