"""Create a SYNTHETIC event log of refund cases for a mid-sized Indian travel agency.

No real company or customer data is used: every case is invented.
The settings below come from Interview 1 with a former travel consultant (the analyst):
  - flights are booked through MakeMyTrip; airline refunds land in the agency's MakeMyTrip wallet,
    and the agency pays the customer from its own bank account
  - hotels are booked directly; after the advance is paid, hotels usually give a credit note
    in the agency's name instead of cash
  - the manager checks and approves every refund; there is no agency cancellation fee
  - 10-15 cancellations in a normal week, about double in disruption weeks
    (conflict, airline technical problems, natural disasters), when suppliers also slow down
  - customers chase about 3 times a week while waiting, mostly on WhatsApp
  - 5 consultants, 2 accounts staff, 1 manager
Values marked (assumed) were not covered in the interview.
Run:  python simulate_log.py   ->  data/refund_event_log.csv, data/refund_cases.csv
"""
import numpy as np, pandas as pd
rng = np.random.default_rng(7)

# ---------------- settings ----------------
START, WEEKS = pd.Timestamp("2025-07-07"), 52
CASES_PER_NORMAL_WEEK = 11                      # interview: 10-15
DISRUPTION_WEEKS = {2, 3, 27, 28, 41}           # (assumed) about 5 bad weeks a year
DISRUPTION_VOLUME, DISRUPTION_SLOWDOWN = 2.0, 1.7   # interview: volume doubles; suppliers slower (assumed 1.7x)
BOOKING = {"International flight": .40, "Domestic flight": .22, "Holiday package": .23, "Hotel only": .15}  # (assumed)
CHANNEL = {"WhatsApp": .65, "Phone call to consultant": .25, "Email": .07, "Walk-in": .03}
CONSULTANTS = [f"Consultant {c}" for c in "ABCDE"]   # interview: 5 consultants
AIRLINE_REFUND_DAYS = {"International flight": 16, "Domestic flight": 9, "Holiday package": 16}  # mean, normal weeks (assumed)
P_HOTEL_CREDIT_NOTE = .75                       # interview: hotels usually give credit notes
P_CREDIT_NOTE_FORGOTTEN = .015                  # interview: 1-2% forgotten
P_HANDOFF_FORGOTTEN, P_CONSULTANT_LEAVE = .06, .05   # (assumed)
WALLET_CHECK_DAYS = 1.0                         # interview: accounts checks the wallet often
P_WALLET_UNCLEAR = .04                          # (assumed) wallet credit hard to link to a booking
APPROVAL_DAYS = 1.0                             # interview: manager approves every refund (time assumed)
P_CUSTOMER_NOT_INFORMED = .30                   # (assumed)
CHASES_PER_WEEK = 3                             # interview
# -------------------------------------------
gamma = lambda mean, shape=2.0: rng.gamma(shape, mean / shape)
pick = lambda d: rng.choice(list(d), p=list(d.values()))
days = lambda x: pd.Timedelta(days=float(x))

events, cases, n = [], [], 0
for w in range(WEEKS):
    disrupted = w in DISRUPTION_WEEKS
    slow = DISRUPTION_SLOWDOWN if disrupted else 1.0
    for _ in range(rng.poisson(CASES_PER_NORMAL_WEEK * (DISRUPTION_VOLUME if disrupted else 1))):
        n += 1
        cid, btype, channel, cons = f"R{n:04d}", pick(BOOKING), pick(CHANNEL), rng.choice(CONSULTANTS)
        has_flight, has_hotel = btype != "Hotel only", btype in ("Holiday package", "Hotel only")
        log = []
        add = lambda act, when, who: log.append((cid, act, when, who))
        t0 = START + pd.Timedelta(weeks=w) + days(rng.uniform(0, 7)) + pd.Timedelta(hours=rng.uniform(-3, 9))
        add("Cancellation requested", t0, "Customer")
        t_quote = t0 + days(gamma(.4 + (.3 if channel in ("Phone call to consultant", "Walk-in") else 0), 1.5))
        add("Refund quoted", t_quote, cons)
        t_conf = t_quote + days(gamma(1.0))
        add("Customer confirmed", t_conf, "Customer")
        leave = rng.random() < P_CONSULTANT_LEAVE
        forgotten = rng.random() < P_HANDOFF_FORGOTTEN
        unclear = rng.random() < P_WALLET_UNCLEAR
        informed = rng.random() >= P_CUSTOMER_NOT_INFORMED
        ends, paid, credit_note = [], pd.NaT, False
        # ---- flight part: MakeMyTrip -> airline -> agency wallet -> agency pays customer
        if has_flight:
            t_cancel = t_conf + days(gamma(.3, 1.5))
            add("Flight cancelled on MakeMyTrip", t_cancel, cons)
            t_ok = t_cancel + days(gamma((.5 if btype != "Domestic flight" else .1) * slow, 1.5))
            add("Airline confirmed cancellation", t_ok, "MakeMyTrip / airline")
            t_tell = t_ok + days(gamma(.7, 1.5) + (rng.uniform(5, 15) if forgotten else 0) + (rng.uniform(4, 10) if leave else 0))
            add("Accounts told refund is due", t_tell, cons)
            t_wallet = t_ok + days(gamma(AIRLINE_REFUND_DAYS[btype] * slow, 2.5))
            add("Refund credited to MakeMyTrip wallet", t_wallet, "MakeMyTrip / airline")
            t_seen = max(t_tell, t_wallet) + days(gamma(WALLET_CHECK_DAYS, 1.5) + (rng.uniform(3, 10) if unclear else 0))
            add("Accounts matched wallet credit", t_seen, "Accounts")
            t_appr = t_seen + days(gamma(APPROVAL_DAYS, 1.5) * (1.5 if disrupted else 1))
            add("Manager approved refund", t_appr, "Manager")
            paid = t_appr + days(gamma(.8, 1.5))
            add("Customer paid by bank transfer", paid, "Accounts")
            ends.append(paid)
        # ---- hotel part: booked directly; usually a credit note in the agency's name
        if has_hotel:
            t_h = t_conf + days(gamma(.6, 1.5))
            add("Hotel cancellation sent", t_h, cons)
            credit_note = rng.random() < P_HOTEL_CREDIT_NOTE
            if credit_note:
                t_cn = t_h + days(gamma(3 * slow))
                add("Hotel credit note issued", t_cn, "Hotel")
                ends.append(t_cn + days(gamma(1)))
                add("Customer told about credit note", ends[-1], cons)
            else:
                t_hr = t_h + days(gamma(8 * slow, 2.5))
                add("Hotel refund received in bank", t_hr, "Hotel")
                if not has_flight:
                    t_appr = t_hr + days(gamma(1.5) + gamma(APPROVAL_DAYS, 1.5))
                    add("Manager approved refund", t_appr, "Manager")
                    paid = t_appr + days(gamma(.8, 1.5))
                    add("Customer paid by bank transfer", paid, "Accounts")
                    ends.append(paid)
                else:
                    ends.append(t_hr)
        end = max(ends)
        if informed and not pd.isna(paid):
            add("Customer told refund is done", paid + days(gamma(.5, 1.5)), cons)
        # chasing: about 3 times a week while waiting, starting a few days after confirming
        n_chase, tc = 0, t_conf + days(gamma(3, 2))
        while tc < end:
            add("Customer chased for update", tc, "Customer"); n_chase += 1
            tc += days(gamma(7 / CHASES_PER_WEEK, 3))
        total = (end - t0) / pd.Timedelta(days=1)
        complaint = (total > 28 and rng.random() < .4) or (n_chase >= 8 and rng.random() < .35)
        if complaint:
            add("Complaint raised", t0 + days(total * .85), "Customer")
        events += log
        cases.append(dict(case_id=cid, booking_type=btype, channel=channel, consultant=cons, disruption_week=disrupted,
                          has_flight=has_flight, has_hotel=has_hotel, hotel_credit_note=credit_note,
                          credit_note_forgotten=credit_note and rng.random() < P_CREDIT_NOTE_FORGOTTEN,
                          handoff_forgotten=forgotten and has_flight, consultant_on_leave=leave and has_flight,
                          wallet_credit_unclear=unclear and has_flight, customer_not_informed=not informed,
                          requested=t0, closed=end, customer_paid=paid, total_days=round(total, 1),
                          chases=n_chase, complaint=complaint))

log = pd.DataFrame(events, columns=["case_id", "activity", "timestamp", "resource"]).sort_values(["case_id", "timestamp"])
log["timestamp"] = log.timestamp.dt.round("min")
cases = pd.DataFrame(cases)
log.to_csv("data/refund_event_log.csv", index=False)
cases.to_csv("data/refund_cases.csv", index=False)
print(f"{len(cases)} cases ({len(cases) / 12:.0f} a month), {len(log):,} events, complaints a month {cases.complaint.sum() / 12:.1f}")
