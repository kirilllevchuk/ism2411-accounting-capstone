# Capstone video guide (target: about 4 minutes)

The assignment requires your face and your screen to remain visible throughout the recording. Share your screen with the `charts/q2_late_payment_rate.png` chart open, and keep your camera visible. Do not read this word-for-word; use it as a rehearsal outline and explain the code in your own words.

## 1. Context (about 30 seconds)

"For my accounting capstone, I analyzed the Accounts Payable Ledger dataset. It started with 5,000 invoice rows and 8 columns. I standardized the column names, cleaned the dates and dollar amounts, corrected expense-category spelling errors, handled missing values, and removed 40 exact duplicate rows. The final dataset contains 4,960 unique invoice records."

## 2. Main finding: late payments (about 2 minutes)

"My main question was: which vendors have the highest percentage of invoices paid after their payment terms? The dataset does not contain a separate payment date or due date, but it does include the payment terms and the number of days taken to pay. So I converted Net 15, Net 30, and Net 60 into 15, 30, and 60 days, then marked an invoice late when Days To Pay was greater than the stated term. I excluded missing payment durations and the invalid 9999 placeholder from this calculation.

"Across 4,863 usable invoices, 1,683 were paid after their stated terms, for an overall late-payment rate of 34.6%. Suncoast Travel Group had the highest rate: 65.8%, or 295 late invoices out of 448 with usable payment-duration data. The chart compares the late-payment rate for each vendor.

"The business implication is that the accounts-payable team should review the processing steps for invoices from the vendors with the highest late rates. It could check invoice approval delays, invoice submission timing, and whether payment runs are scheduled early enough to meet Net terms. The company should investigate the reasons before changing payment practices."

## 3. One additional finding (about 45 seconds)

"I also found 40 exact duplicate rows across 40 invoice numbers. Those repeated rows represent $135,056.95 in net recorded invoice amount. This does not prove the company paid the invoices twice, but it does indicate a data-entry or duplicate-recording control issue. Matching vendor name, invoice number, and amount before posting or paying could help prevent repeat entries."

## 4. What I would analyze next (about 30 seconds)

"With more data, I would want actual payment dates, invoice approval dates, and payment status. That would help separate late internal processing from vendor submission delays and confirm whether any duplicate invoices resulted in duplicate payments."

## Recording checklist

- Keep the total recording under 5:00; aim for about 4:30.
- Keep your face and your shared screen visible for the whole video.
- Make sure the chart labels and numbers are readable.
- Test your microphone and recording for 20 seconds, then play it back.
- Upload to YouTube as **Public** and select **No, it's not made for kids**.
- Replace `VIDEO_ID` in the README thumbnail link with the ID from the Public YouTube URL.
