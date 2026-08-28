"""
load_to_fabric.py  (Day-2 stretch goal - fully automated path)
----------------------------------------------------------------
OneLake exposes an ADLS-Gen2-compatible API, so a Fabric Lakehouse's
"Files" area can be written to directly from Python with a service
principal - no manual drag-and-drop needed.

If you don't have time to register an Azure AD app before Sunday, SKIP
this script and just drag-and-drop the exported parquet files from
data/processed/gold_export/ into the Lakehouse "Files" pane in the
Fabric UI instead - it's the same destination, just done by hand.
This script is what makes the pipeline fully "automated end to end"
if you have the extra hour to set up the service principal.

Setup (one-time):
    1. Fabric admin portal -> enable "Service principals can use
       Fabric APIs" for the tenant (or use your own account via
       DefaultAzureCredential during interactive testing).
    2. Azure AD -> App registrations -> New registration -> copy
       Application (client) ID, Directory (tenant) ID, create a
       client secret.
    3. Fabric workspace -> Manage access -> add the app as Contributor.
    4. Fill in FABRIC_* and AZURE_* values in .env.

Run:
    python scripts/load_to_fabric.py
"""
import os
import sys

from azure.identity import ClientSecretCredential
from azure.storage.filedatalake import DataLakeServiceClient

ACCOUNT_URL = os.getenv("FABRIC_ONELAKE_ACCOUNT_URL", "https://onelake.dfs.fabric.microsoft.com")
WORKSPACE = os.getenv("FABRIC_WORKSPACE_NAME")
LAKEHOUSE = os.getenv("FABRIC_LAKEHOUSE_NAME")
TENANT_ID = os.getenv("AZURE_TENANT_ID")
CLIENT_ID = os.getenv("AZURE_CLIENT_ID")
CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET")

LOCAL_EXPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "gold_export")


def main():
    missing = [n for n, v in {
        "FABRIC_WORKSPACE_NAME": WORKSPACE, "FABRIC_LAKEHOUSE_NAME": LAKEHOUSE,
        "AZURE_TENANT_ID": TENANT_ID, "AZURE_CLIENT_ID": CLIENT_ID,
        "AZURE_CLIENT_SECRET": CLIENT_SECRET,
    }.items() if not v]
    if missing:
        print(f"Skipping automated Fabric upload - missing env vars: {', '.join(missing)}")
        print("Fall back: manually upload files from data/processed/gold_export/ "
              "into the Lakehouse 'Files' pane in the Fabric UI.")
        sys.exit(0)

    credential = ClientSecretCredential(TENANT_ID, CLIENT_ID, CLIENT_SECRET)
    service_client = DataLakeServiceClient(account_url=ACCOUNT_URL, credential=credential)
    fs_client = service_client.get_file_system_client(file_system=WORKSPACE)

    if not os.path.isdir(LOCAL_EXPORT_DIR):
        print(f"No files found at {LOCAL_EXPORT_DIR}. Run the export step first.")
        sys.exit(1)

    for fname in os.listdir(LOCAL_EXPORT_DIR):
        local_path = os.path.join(LOCAL_EXPORT_DIR, fname)
        remote_path = f"{LAKEHOUSE}.Lakehouse/Files/bronze/{fname}"
        file_client = fs_client.get_file_client(remote_path)
        with open(local_path, "rb") as f:
            data = f.read()
        file_client.upload_data(data, overwrite=True)
        print(f"Uploaded {fname} -> onelake://{WORKSPACE}/{remote_path}")


if __name__ == "__main__":
    main()
