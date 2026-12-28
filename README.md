# Fixing slow travel refunds: a business analysis project

Before my MSc, I worked as a travel consultant at a travel agency in India for 20 months. Refunds were one of our biggest headaches. Customers waited weeks for their money and kept messaging us for updates. In this project I took that problem through the full business analyst process, from an interview to a Jira backlog that is ready to build.

**Files to start with:** [BRD (PDF)](docs/BRD_Refund_Tracker.pdf) · [Slide deck (PDF)](docs/Refund_Project_Deck.pdf) · [Analysis notebook](refund_process_analysis.ipynb)

The agency is not named and no real customer data is used. The data in this repo is a sample (synthetic) data set that I built to match my own interview.

## The problem

- About 52 cancellations a month, with 5 consultants, 2 accounts staff and 1 manager
- A flight refund takes about 18 days in a normal case, and about 1 in 5 takes over 30 days
- Each waiting customer messages about 3 times a week asking "any update?"
- Consultants spend about 260 hours a month on refund follow-ups instead of selling
- About 10 refund complaints a month

## What I did

1. **Interview.** I interviewed myself as the subject-matter expert (a former consultant), using a written interview script, and recorded real cases such as a cancelled Dubai package trip.
2. **Process map.** I mapped the current refund process in BPMN with 6 lanes (customer, consultant, airline via MakeMyTrip, hotel, accounts, manager) and marked 8 pain points.
3. **Data analysis.** I built a sample event log of 624 refund cases (11,098 time-stamped events) and used Python to measure where the time goes, which problems cause delays, and how much the chasing costs.
4. **Root cause.** I used a fishbone diagram and 5 whys.
5. **Solution and BRD.** I designed the new process and wrote a business requirements document: 8 business requirements, 14 functional requirements, business rules, other requirements, a business case and a traceability matrix.
6. **Jira.** I wrote 14 user stories with Given / When / Then acceptance criteria, grouped them into 5 epics, and set them up in Jira with the 8 "Must" stories in Sprint 1.

## What I found

I expected the problem to be speed. The data showed it was visibility.

- The airline refund through MakeMyTrip takes about **75%** of the time. The agency can't change that.
- The agency's own steps after the money comes back take only about **3 days**.
- The real cost is that customers wait without any updates, so they keep chasing. Complaints are rare under 3 weeks but hit 66% of cases that take 4 to 6 weeks.
- Making the hand-off to accounts automatic would save less than a day. Automatic customer updates could cut chasing by about 70% (an estimate to test).

![Where the time goes](figures/fig2_where_time_goes.png)

## The solution

A simple refund tracker on the agency's own Zoho tools, with automatic WhatsApp updates:

1. Every cancellation is logged on day 1 with a case number and an owner
2. The customer gets WhatsApp updates at each step, with an expected refund date
3. Accounts sees every refund that is due without being told
4. The manager still approves every refund (agency policy), but from one queue
5. Hotel credit notes go into a list with expiry reminders
6. Late airline refunds get flagged, and in a bad week one message goes to everyone affected

![New process](process_map/refund_process_to_be_map.png)

## Business case (base case)

| | |
|---|---|
| Consultant hours freed a month | 130 |
| Net benefit a month | ₹14,900 |
| One-time set-up | ₹50,000 |
| Pays back in | about 3.4 months |

The time saved and the set-up costs are estimates. The BRD shows careful and hopeful cases too, and recommends a free 4-week trial first.

## Jira backlog

![Jira backlog](images/jira_backlog.png)

![Example user story](images/jira_story.png)

## Files in this repo

```
docs/
  BRD_Refund_Tracker.pdf            business requirements document
  Refund_Project_Deck.pdf / .pptx   6-slide summary
process_map/
  refund_process_as_is.bpmn         current process (opens in bpmn.io)
  refund_process_to_be.bpmn         new process
  *_map.png                         pictures of both maps
  make_bpmn.py, make_bpmn_to_be.py  scripts that build the maps
refund_process_analysis.ipynb       data analysis (process mining)
simulate_log.py                     builds the sample data set
data/                               sample event log, cases and results
figures/                            charts from the notebook
phase3/
  jira_import_refund_tracker.csv    epics and user stories for Jira
  stories.py, stories.json          user stories and acceptance criteria
  business_case.py, .csv            business case numbers
images/                             Jira screenshots
```

## Tools

BPMN 2.0 (bpmn.io), Python (pandas, NumPy, matplotlib), Jupyter, Jira, Google Docs and Google Slides.

## Limits

- The data is synthetic. It is built from one expert interview, not from company records, so the numbers show the method and the likely shape of the problem.
- Costs, time saved and some process times are estimates. These are marked in the BRD and in `simulate_log.py`.
- With a real export from the booking and accounts systems, the same notebook would run without changes.

## How to run it

```
pip install pandas numpy matplotlib seaborn jupyter
python simulate_log.py
jupyter notebook refund_process_analysis.ipynb
```

Ashok Kanchuboina · MSc Business Analytics, University of Birmingham
