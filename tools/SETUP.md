# Switching on the automation (about 10 minutes, once)

Until this is done the site still works: people who try to join are saved in your sheet and nobody is charged.

1. **WhatsApp:** open the group, Invite via link, Reset link. The old link is public, so anyone can still use it. Copy the new one.
2. **Razorpay:** Account & Settings, API Keys, Generate Live Key. Copy the Key Id and Key Secret.
3. **Google:** open the sheet your join form saves to, signed in as hungryblr1@gmail.com. Extensions, Apps Script. Keep a copy of the old code, delete it, then paste everything from `tools/automation.gs`. Save.
4. **Deploy:** Deploy, Manage deployments, pencil icon, Version: New version, Deploy. Do not choose "New deployment": that changes the address.
5. **Set up:** reload the sheet. In the new HUNGRYBLR menu choose "1. Set up", allow access, then paste the three things from steps 1 and 2. If it asks for permission first, choose "1. Set up" again afterwards.
6. **Test:** join on the site yourself. You can refund the payment in Razorpay.
7. If anyone was waiting, choose "2. Email payment links to people waiting".

Never paste the Key Secret into the website, GitHub or a chat.

# Publishing a newsletter

Upload the issue's HTML file into the `issues/` folder on GitHub. The site updates itself, and subscribers are emailed the next morning.
Google allows about 100 emails a day from a normal Gmail account. If the list is longer, the rest go out the next day.
