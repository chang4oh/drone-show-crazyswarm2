# Vercel + Ubuntu ground computer

The website is ready to deploy, but no Vercel deployment or public lab endpoint has been created or tested for you. It uses HTTPS request/response polling (one second); no WebSocket, TCP or UDP programming is needed for the website. ROS/Gazebo retain their own transports locally.

The ground computer owns SQLite message history, six expiring color slots, the queue and actual controller telemetry. Vercel proxies only join, leave, submit and status; flight controls are never exposed. If the lab is offline, submissions fail visibly rather than being falsely accepted. Display names are labels, not verified identities.

1. On Ubuntu, generate a secret: `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`.
2. Set `LAB_API_TOKEN` to that value in the terminal launching the show/web server. Restart any existing web server. Do not commit the secret.
3. Provide a secure HTTPS reverse tunnel to `http://127.0.0.1:8080`. Keep port 8080 private using the host firewall. The tunnel must preserve `X-Lab-Token` and `Authorization`. A domain/tunnel account is needed; none is bundled. Do not expose an unauthenticated API directly.
4. In Vercel, import this **vercel/** folder as the project root, framework Other. Output directory `public`; no build command. Or run the commands below after installing and authenticating the Vercel CLI.
5. Add server-only environment variables `LAB_API_URL=https://your-lab-endpoint` and `LAB_API_TOKEN=<same secret>` for the deployment environments you use. Never prefix these with `NEXT_PUBLIC_`.
6. Deploy and open the page on two phones. Join under different names/colors, submit from each, confirm both histories scroll and the ground console reports MESSAGE RECEIVED then MESSAGE START. Check actual LEDs and next-message transition.

```bash
cd ~/drone-show-crazyswarm2/vercel
vercel login
vercel link
vercel env add LAB_API_URL production
vercel env add LAB_API_TOKEN production
vercel --prod
```

When LAB_API_TOKEN is set, direct local browser API calls are intentionally denied because they lack the server secret: use the Vercel page. For trusted-LAN-only operation, unset LAB_API_TOKEN before launching and do not expose the API publicly. Public websites can attract slot occupation/spam; enable Vercel access protection or a private event access policy before public advertising. Six active visitors is a capacity rule, not an authentication system.

Validation here: Node proxy unit tests and local HTTP/inbox/controller tests only. Live Vercel/tunnel/network tests remain required.
