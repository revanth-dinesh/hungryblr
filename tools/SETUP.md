# Switching on the automation (about 10 minutes, once)

Until this is done the site still works: people who try to join are saved in your sheet and nobody is charged.

1. **WhatsApp:** done on 24 December 2026. The old public link no longer works and the new one is saved privately in the script.
2. **Google code:** done on 24 December 2026. The new code is saved in Apps Script but not live yet (that is step 5).
3. **Razorpay:** Account & Settings, API Keys. If a live key already exists, check what uses it before regenerating, because the old one stops working. Copy the Key Id and Key Secret.
   **Sender:** in Gmail as revanth110022@gmail.com, Settings, Accounts, "Send mail as", add hungryblr1@gmail.com and confirm it. Do this before step 4. Without it, emails go out from revanth110022@gmail.com.
4. **Set up:** open the "HungryBLR Join Form" sheet, signed in as revanth110022@gmail.com (the account that owns it). In the HUNGRYBLR menu choose "1. Set up" and allow access, then choose "1. Set up" again. Leave the WhatsApp box empty (it is already saved) and paste the two Razorpay keys.
5. **Go live, only after step 4:** Extensions, Apps Script, Deploy, Manage deployments, pencil icon, Version: New version, Deploy. Do not choose "New deployment": that changes the address.
6. **Test:** join on the site yourself. You can refund the payment in Razorpay.
7. If anyone was waiting, choose "2. Email payment links to people waiting".

Never paste the Key Secret into the website, GitHub or a chat.

# Publishing a newsletter

Upload the issue's HTML file into the `issues/` folder on GitHub. The site updates itself, and subscribers are emailed the next morning.
Google allows about 100 emails a day from a normal Gmail account. If the list is longer, the rest go out the next day.
