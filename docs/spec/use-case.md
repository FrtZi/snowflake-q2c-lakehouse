# Use case: quote-to-cash performance at a B2B telecom operator

[← Overview](../../ARCHITECTURE.md) · Status: **draft, to be validated by Frantz**

The company, its customers, products and figures are fictitious, and every record is generated. Nothing here
comes from a real organisation.

## The company

**Altaira Telecom** is a fictional business-to-business operator based in Luxembourg. It sells to companies in
Luxembourg, Belgium, France and Germany from a single Luxembourg legal entity, invoicing in euros. Customers fall
into four segments: SME, Mid-Market, Enterprise and Public sector. Sales are organised in teams by country.

Altaira Telecom wants to measure how well it turns a quote into cash for its two most complex products, find the root
causes of delays and rework, and stop keeping the same figures in several spreadsheets.

## The two products

| | Business Fibre & SD-WAN | Mobile Fleet |
|---|---|---|
| What is sold | Per site: fibre access (1 or 10 Gbps), a managed router, optional SD-WAN, static IPs, premium SLA | Per line: a SIM with a data plan, optional handset, optional device management, number porting from another operator |
| Charges | One-time installation fee, then monthly recurring | Handsets and activation one-time, then monthly per line |
| Contract | 36 months | 24 months |
| Fulfilment | Feasibility check → site survey → router shipped → installation → provisioning → activation → customer acceptance | SIMs and handsets shipped → porting request → porting date → activation |
| Typical lead time | Weeks | Days |
| Typical order | 1 to 12 sites | 5 to 200 lines |

## The process, from quote to cash

| Stage | Starts when | Ends when |
|---|---|---|
| Quote | the quote is created | the customer signs it (or it is lost or expires) |
| Order validation | the quote is signed | the order is released: credit check and customer data complete |
| Fulfilment | the order is released | the last service of the order is activated and accepted |
| Billing | the service is activated | the first invoice is posted |
| Collection | the first invoice is posted | the first invoice is fully paid |

A **case** is one quote that became an order. It closes when its first invoice is paid. Monthly invoices that
follow still count for the collection indicators, but not for the case's cycle time. All the lines or sites of an
order are activated together, so its first invoice is never ambiguous.

Every stage can **loop back**: a quote revised, an order amended, an installation repeated, an invoice credited
and issued again, a dispute. The simulator generates these backward events at each of the five stages; they are
what First Time Right measures.

## Indicators

### Funnel
- Quotes created → signed → released → activated → first invoice posted → first invoice paid, per product.
- Lost and expired quotes leave the funnel at the quote stage: they show in the conversion rates, not as errors.

### Cycle time
Every duration is given in **calendar days**, and also in **working days** (weekends and Luxembourg public
holidays excluded, the calendar of the selling entity).
- **Quote-to-invoice cycle time** (headline): from quote creation to the first invoice posted.
- **Quote-to-cash cycle time**: from quote creation to the first invoice fully paid.
- **Stage duration**: each stage of the table above, so that the stage driving a slow case is visible.

### First Time Right
- A **rework event** is a loop back in the process: a new quote revision, an order amendment, a failed or repeated
  fulfilment step, a credit note, a dispute.
- Each rework event has a **reason**. A reason is either an **internal error** (process, people, data or system)
  or **not an error** (asked by the customer, or a control working as intended).
- A stage is **First Time Right** when it has no rework event with an internal-error reason. A case is First Time
  Right when all its stages are.
- First Time Right is measured on **cases only**, the won quotes. A lost or expired quote is not an error: it
  leaves the funnel.

| Stage | Internal errors | Not errors |
|---|---|---|
| Quote | wrong tariff or discount, invalid configuration, discount approval rejected | customer change |
| Order validation | missing customer data, wrong quantity | credit hold |
| Fulfilment | site not serviceable (sold without feasibility), failed installation, wrong equipment shipped, porting rejected for wrong data, provisioning failure | site not ready |
| Billing | wrong tariff billed, wrong pro-rata, wrong VAT treatment, wrong billing address | |
| Collection | dispute caused by our invoice error | late payment, dispute about the service itself |

### Collection
- **Days sales outstanding (DSO)**: receivables open at month end ÷ amount invoiced in the month × days in the month.
- **Aging** of open receivables by days past due: not due, 1–30, 31–60, 61–90, over 90.
- **On-time payment rate**: share of invoices paid by their due date.
- **Dispute rate**: share of invoices disputed, split by whether our own error caused the dispute.

## Questions the dashboard and the agent answer

1. How many quotes turn into cash, how long does it take from quote to first invoice per product, and which stage
   drives it?
2. What share of cases are First Time Right, per stage and product, and how is it trending?
3. What are the main root causes of rework, by reason, category and team, and how many days do they cost?
4. Which segments, countries and sales teams perform worst, and why?
5. How much cash is outstanding and late, which customers are at risk, and how much of the late cash comes from
   our own billing errors?

## What the data must reveal

The simulator plants these patterns, so the analysis has something real to find. Their rates and dates are
parameters, not code.

| Pattern | Root cause category | Visible as |
|---|---|---|
| One sales team quotes fibre without a feasibility check | process | site not serviceable, weeks of extra fulfilment |
| Porting data is re-typed from customer emails, mostly for SME customers | data | porting rejected, a few days lost |
| Discounts above the approval threshold are overridden by hand | process | pricing errors, approval rejections |
| A provisioning platform release fails for ten weeks in spring 2026 | system | provisioning failures spike |
| Customers outside Luxembourg are billed without the reverse-charge VAT mention | data | credit notes, disputes, late payments |
| Mobile lines activated mid-month get a wrong pro-rata first invoice | system | credit notes on first invoices |
| From July 2026, the feasibility check becomes mandatory before quoting fibre | improvement | fewer feasibility failures after that date |

Activity follows the seasons: quieter in August, busier in the last quarter.

## Volumes and period

- January 2025 to October 2026, about 22 months.
- About 400 customers and 3,500 quotes (around 8 per working day), about 55 % of which are won: roughly 1,900
  cases.
- Monthly invoicing for every active contract: around 20,000 invoices over the period.

## Out of scope

Marketing and lead generation, renewals and churn, purchasing, network operations beyond provisioning, payment
providers. Each can be added later without changing the indicators above.

## Assumptions

- Durations in calendar days, also given in working days on the Luxembourg calendar.
- First Time Right on cases only; lost and expired quotes appear in the funnel.
- An order is activated in one go, so the invoice that closes its case is its first one.
- One legal entity, in Luxembourg: cross-border VAT is a planted pattern, not a structural complexity.
