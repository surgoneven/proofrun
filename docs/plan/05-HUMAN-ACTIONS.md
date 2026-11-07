# 05-HUMAN-ACTIONS — Operator Action Guide

**Notice to Human Operator:**
You are non-technical. You do not need to write or debug code. Follow these instructions in the exact sequence shown below. Each block gives exact click paths, copy-paste steps, and expected results.

---

## Action 1: Get Vultr Serverless Inference Key & Select Models

*When needed:* **Before Part P06 (T+14)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Obtain Vultr Serverless Inference API Key and active Model IDs
Where: Vultr Customer Portal (https://my.vultr.com/)
Steps:
  1. Click on "Products" in the left navigation sidebar.
  2. Select "Serverless Inference".
  3. If you have not created a subscription, click "Deploy Inference" (choose the standard plan).
  4. Once active, locate your API Key and click the Copy icon.
  5. Click on the "Models" tab in Serverless Inference.
  6. Look at the available models and choose:
     - 2 models suitable for code generation (e.g., glm-5.3 primary, qwen3.8-27b fallback, or glm-5.2 / mimo-v2.6-pro).
     - 1 model suitable for fast explanations (e.g., deepseek-v4.1-flash-1017 or glm-5.3-flash). Note: P06 will run a bake-off among glm-5.3, glm-5.2, qwen3.8-27b, deepseek-v4.1-flash-1017, mimo-v2.6-pro and minimax-m3.1-flash.
     Write down their exact model ID strings as shown on the screen.
  7. Paste the API key and chosen model names to me in the chat.
Expected result: You have 1 API key string and 3 model ID strings.
If it looks different: Send me a screenshot of the Serverless Inference dashboard.
=============================
```

---

## Action 2: Authenticate GitHub on the Server

*When needed:* **Before pushing code or syncing repo on VM-A (T+2)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Authorize the server to push and pull your GitHub repository
Where: Windows Terminal (or Antigravity chat when prompted)
Steps:
  1. I will execute `gh auth login` on the server using the web flow.
  2. A one-time code (e.g. `ABCD-1234`) will appear in our chat.
  3. Open your browser and go to: https://github.com/login/device
  4. Paste the 8-character code and click "Continue".
  5. Click "Authorize github".
Expected result: Terminal prints "Authentication complete. Logged in as <your_username>".
If it looks different: Ensure you are logged into your correct GitHub account in that browser.
=============================
```

---

## Action 3: Configure Vultr Firewall for VM-A (Control Plane)

*When needed:* **During Part P01 (T+3)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Open HTTP and HTTPS ports for ProofRun while protecting SSH
Where: Vultr Customer Portal -> Network -> Firewall
Steps:
  1. Click "Add Firewall Group".
  2. Enter the Description: "proofrun-control-fw" and click "Add".
  3. Under "Inbound IPv4 Rules", add:
     - Action: Accept | Protocol: TCP | Port: 80 | Source: 0.0.0.0/0
     - Action: Accept | Protocol: TCP | Port: 443 | Source: 0.0.0.0/0
     - Action: Accept | Protocol: TCP | Port: 22 | Source: My IP (Vultr auto-detects your IP)
  4. Go to Products -> Compute -> click on "proofrun-control" (IP 64.177.12.214).
  5. Click "Settings" in the top tabs -> click "IPv4".
  6. Under "Firewall Group", select "proofrun-control-fw" from the dropdown and click "Update".
Expected result: The firewall group shows "Linked" to proofrun-control.
If it looks different: Check that the status shows active green.
=============================
```

---

## Action 4: Set Up Free Domain & DNS for Automatic HTTPS

*When needed:* **Between P01 and P10 (T+4 to T+20)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Point a domain name to VM-A (64.177.12.214) so Caddy issues automatic SSL certificates
Where: DuckDNS (free) OR your own Domain Registrar (e.g. Namecheap, Cloudflare, GoDaddy)
Option A (Free DuckDNS - Recommended):
  1. Go to https://www.duckdns.org/ and sign in with GitHub or Google.
  2. In the "domains" field, choose a subdomain name: e.g. "proofrun-agent"
  3. In the "current ip" field, enter: 64.177.12.214
  4. Click "add domain".
  5. Your domain is now: proofrun-agent.duckdns.org
  6. Paste this domain name back to me in the chat.
Option B (Your Own Domain):
  1. In your registrar's DNS panel, add an "A Record":
     - Host / Name: proofrun (or @ for root)
     - Value / Target: 64.177.12.214
     - TTL: Automatic or 300 seconds
  2. Paste your full domain name back to me in the chat.
Expected result: The domain points to 64.177.12.214.
=============================
```

---

## Action 5: Confirm Payment Method on Vultr (To Guard Against Judging Shutdown)

*When needed:* **Before Feature Freeze (T+35)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Ensure Vultr instances do not suspend during hackathon judging
Where: Vultr Customer Portal -> Billing -> Billing Overview
Steps:
  1. Check your remaining Hackathon Promotional Credit balance.
  2. Ensure you have a valid credit card or PayPal linked on file as backup so instances never shut down unexpectedly if credits expire.
  3. Ensure instance hourly billing is active.
Expected result: Account is in good standing with zero suspension warnings.
=============================
```

---

## Action 6: Record the 3-Minute Demo Video

*When needed:* **At T+41 (Nov 8, ~21:15 BDT)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Record the screen demonstration video
Where: Your Windows PC using OBS Studio OR Windows Game Bar (Win + G)
Steps:
  1. Open an Incognito / Private browser window at: https://<your_domain>/
  2. Open the recording script: `docs/plan/04-DEMO-AND-SUBMISSION.md` section 1.
  3. Record the 8 beats in sequence:
     - Beat 1: State the problem (15s).
     - Beat 2: Introduce ProofRun (15s).
     - Beat 3: Click "Use sample data" -> "Reconcile Payments" -> watch timeline (45s).
     - Beat 4: Show the Receipt page, gold seal, and green browser checks (30s).
     - Beat 5: Expand "Tamper with it" -> edit number -> show TAMPERED stamp (30s).
     - Beat 6: Open Red Team Lab -> Launch Attack Suite -> 15/15 blocked (30s).
     - Beat 7: Show architecture & $0.03 cost per run (20s).
     - Beat 8: Conclude (5s).
  4. Save video as MP4 (1080p, 30fps).
  5. Upload to YouTube as "Unlisted" OR save file for direct upload to lablab.ai.
Expected result: A clear 3 to 3.5 minute MP4 video file.
=============================
```

---

## Action 7: Final Submission on lablab.ai

*When needed:* **At T+46 (Nov 9, ~02:15 BDT — 3 hours before deadline)**

```
=== HUMAN ACTION REQUIRED ===
Goal: Submit ProofRun to the Vultr: Agent Rush Hackathon
Where: https://lablab.ai/event/vultr-agent-rush -> "Submit Project"
Steps:
  1. Log into your lablab.ai account.
  2. Navigate to the Vultr Agent Rush event and click "Submit Project".
  3. Title: Paste from `docs/plan/04-DEMO-AND-SUBMISSION.md §6`
     "ProofRun — The Notary for AI Agents"
  4. Short Description: Paste from `docs/plan/04-DEMO-AND-SUBMISSION.md §6`
  5. Long Description: Paste full markdown from `docs/plan/04-DEMO-AND-SUBMISSION.md §6`
  6. Tags: Select or type tags from `docs/plan/04-DEMO-AND-SUBMISSION.md §6`
  7. GitHub Repository: Paste your public GitHub URL.
  8. Demo URL: Paste your live https://<your_domain>/ URL.
  9. Video: Add YouTube link or upload MP4.
  10. Cover Image: Upload the generated cover image.
  11. Challenge Selection: Select "Challenge 1: Blast Radius Zero".
  12. Click "Submit".
Expected result: Screen displays "Submission Successful!" with a green checkmark.
If it looks different: Message me immediately with any error message.
=============================
```
