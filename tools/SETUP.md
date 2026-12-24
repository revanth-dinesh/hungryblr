# Switching on the automation (about 10 minutes, once)

Until this is done the site still works: people who try to join are saved in your sheet and nobody is charged.

Done on 24 December 2026: the private WhatsApp link is saved in the script and the old public link no longer works, and member emails can go out from hungryblr1@gmail.com.

1. **Razorpay:** Account & Settings, API Keys. If a live key already exists, check what uses it before regenerating, because the old one stops working. Copy the Key Id and Key Secret.
2. **Set up:** open the "HungryBLR Join Form" sheet, signed in as revanth110022@gmail.com (the account that owns it). In the HUNGRYBLR menu choose "1. Set up" and allow access, then choose "1. Set up" again. Leave the WhatsApp box empty (it is already saved) and paste the two Razorpay keys.
3. **Go live, only after step 2:** Extensions, Apps Script. The code there should be the same as `tools/automation.gs`. Then Deploy, Manage deployments, pencil icon, Version: New version, Deploy. Do not choose "New deployment": that changes the address.
4. **Test:** join on the site yourself. You can refund the payment in Razorpay.
5. If anyone was waiting, choose "2. Email payment links to people waiting".

Never paste the Key Secret into the website, GitHub or a chat.

# Publishing a newsletter

Upload the issue's HTML file into the `issues/` folder on GitHub. The site updates itself, and subscribers are emailed the next morning.
Google allows about 100 emails a day from a normal Gmail account. If the list is longer, the rest go out the next day.

# Adding or changing an answer

The answers live in `tools/answers/`, one file each. To add one, copy a file there and give it a short name with hyphens, because the name becomes the web address. Each file has three parts with a line of `---` between them:

1. The details: the question, the one-line answer (`short`), who it is for, extra search words, and the day you checked it.
2. The answer itself.
3. The sources, one a line: name, then ` | `, then the link.

`plate` and `photo` are names of pictures already in `assets/img/`, for example `thali` and `chai`. When you save the file on GitHub, the page, the search box, the share picture and Google's list of pages update by themselves.

Rules and prices change. When you check an answer again, change its `checked` date.

# The member list on the home page

People who tick "Show my name and business on this website's list of members" when they join appear under "Already at the table". Only the name and business are shown. The list stays hidden until 8 people have ticked it.
To take someone off, empty their "Show on site" cell in the Members tab. To add a member who has said yes, type Yes there.

# Questions sent from the Answers page

They arrive at hungryblr1@gmail.com and are saved in the Enquiries tab. Press Reply to answer.
