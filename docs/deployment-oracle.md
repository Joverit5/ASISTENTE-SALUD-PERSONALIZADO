# Oracle Free Tier deployment

## VM setup
1. Create an Oracle Linux or Ubuntu VM (1-2 vCPU, 1-2 GB RAM).
2. Open ports 8080 (UI) and 8000 (API) in the security list.
3. Install Docker and Docker Compose.
   - Ubuntu: `scripts/oracle_ubuntu_setup.sh`
   - Oracle Linux 8/9: `scripts/oracle_ol8_setup.sh`

## Deploy
1. Copy the project to the VM (git clone or scp).
2. Create `.env` from `.env.example` and update SMTP if needed.
3. Run:
   - `scripts/deploy_compose.sh`
4. Access the UI at `http://<vm-public-ip>:8080`.

## Tips
- Use a reverse proxy and HTTPS for production.
- For demo, the HTTP setup is enough.
