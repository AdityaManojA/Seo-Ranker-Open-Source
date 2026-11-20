---
name: seo-reviews
description: Review generation and management - review request links and messages (WhatsApp, SMS, email, QR), follow-ups, replying to positive and negative reviews, handling fake reviews. Use for "get more Google reviews", "review request message", "reply to this review", "bad review", "review QR code".
---

# Reviews

Reviews drive local prominence and conversion. The whole job is: ask every customer, make
it one tap, and answer every review.

## Policy first

These apply on Google and most platforms, and breaking them gets reviews removed or
profiles suspended:

- **Ask everyone.** Asking only happy customers, or sending unhappy ones to a private form
  instead ("review gating"), is prohibited.
- **Nothing in return.** No discounts, freebies or contest entries for a review.
- **No fake reviews**: none written by staff, family, the owner, or bought.
- **No reviews written for the customer.** Do not draft review text for people to paste.
- Do not ask for a bulk of reviews in one day; ask steadily as customers are served.

If the user asks for any of these, decline that part and offer the legitimate version.

## The review link

Find the Place ID with Google's Place ID Finder, then:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" local review-link --place-id <PLACE_ID> business.json --phone "+91 98xxxxxxxx"
```

Prints the direct "write a review" link and, with `--phone`, a WhatsApp link with the
request pre-filled for that customer. Turn the review link into a QR code with any QR
generator and print it for the counter, the bill and the packaging.

## The request

Send it soon after the visit or delivery, by the channel the customer already uses.
Messaging a customer needs their consent to be contacted; for WhatsApp at volume use the
official Business platform with an approved template, not bulk messages from a personal
number.

Template (adapt the voice, keep it short):

> Hi {name}, thank you for visiting {business} today. If you have a minute, we would be
> grateful for an honest review: {link}

One follow-up after three to five days, then stop. Train staff to ask in person; a spoken
request followed by the link works best.

## Replying

Reply to every review, within a few days. Write each reply fresh.

**Positive:** thank them by name, mention the specific thing they mentioned, and say one
true thing about it. Two or three sentences.

**Negative:**
1. Thank them and acknowledge the specific problem without arguing.
2. Apologise where the business was at fault. Do not admit to things that did not happen.
3. Say what has been or will be done.
4. Offer a direct contact to resolve it.
5. Never reveal personal or order details, and never accuse the reviewer.

Mention the service and place naturally if it fits ("glad you enjoyed the sourdough"), but
do not stuff keywords into replies: it reads badly and does nothing.

When drafting replies, give the owner the draft to post. Flag any review that needs a
human decision (a safety complaint, a legal threat, a refund).

## Fake or abusive reviews

Report through the profile's "Report review" with the policy it breaks (spam, off-topic,
conflict of interest, harassment). Reply once, calmly, for the benefit of other readers
("we have no record of this visit; please contact us at ..."). A low rating alone is not
a violation.

## Track

Monthly: number of reviews, average rating, share replied to, median reply time, and
recurring themes in the text. The themes are the most useful part: they tell the business
what to fix and what to say on its pages.
