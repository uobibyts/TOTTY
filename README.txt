EMAIL MONITOR BOT (bina Telegram) - Setup, sirf mobile se

NOTIFICATIONS 2 tareeqon se milti hain:
 A) ntfy app (push notification, free, account nahi chahiye)
 B) Render URL ka web page (har email ki summary list mein, 60 sec auto-refresh)

1) NTFY (push notification)
 - Play Store / App Store se "ntfy" app install karo.
 - App mein "+" dabao, ek lamba random topic naam likho (e.g. rehan-mail-8f3k29x) -> Subscribe.
 - Wahi naam NTFY_TOPIC mein daalna. Topic naam secret rakho.

2) GMAIL APP PASSWORD
 - Google Account -> Security -> 2-Step Verification ON.
 - "App passwords" -> naya banao -> 16 letter password (EMAIL_PASS).
 - Gmail Settings -> Forwarding and POP/IMAP -> IMAP Enable.
 (Outlook/Yahoo: IMAP_HOST = outlook.office365.com / imap.mail.yahoo.com)

3) AI KEY (Groq - free)
 - console.groq.com par signup -> API Keys -> Create -> key copy karo (GROQ_API_KEY).
 - Na do to simple text preview milega.
 - xAI Grok use karna ho to LLM_BASE_URL=https://api.x.ai/v1 aur LLM_MODEL=<model naam> set karo.

4) DEPLOY (Render free)
 - Files GitHub repo mein upload karo.
 - render.com -> New -> Web Service -> repo -> Runtime: Docker.
 - .env.example wale variables Environment mein daalo -> Deploy.
 - Free plan 15 min baad so jata hai: uptimerobot.com par free monitor banao
   jo Render URL ko har 5 min ping kare.

Pehli run par purane emails ki summary nahi aati, sirf naye emails ki.
