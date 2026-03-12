---
name: deploy
description: Deploy local code to the Pi Zero and optionally restart the app. Use when the user wants to push code changes to the Pi.
---

Deploy the project to the Pi Zero over SSH.

Steps:
1. Read `.env` to get connection details (`PI_HOST`, `PI_USER`, `PI_PROJECT_DIR`)
2. Run rsync to sync local files to the Pi:
   ```bash
   rsync -av --exclude='.git' --exclude='__pycache__' --exclude='.env' ./ <PI_HOST>:<PI_PROJECT_DIR>/
   ```
3. Confirm the sync completed successfully
4. Ask the user if they want to restart the app. If yes, SSH in and restart the systemd service:
   ```bash
   ssh <PI_HOST> 'sudo systemctl restart btc-screen.service'
   ```
5. Optionally tail the logs to confirm it started cleanly:
   ```bash
   ssh <PI_HOST> 'journalctl -fu btc-screen.service --lines=20'
   ```
