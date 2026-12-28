# What the model needs to do

A business applies for a small business loan. These stories cover only the
model's job, told from its side.

Assumed, and not covered here: files arrive already checked and turned into
text, and a loan officer is assigned to each application.

**Authority:** I act only with authority delegated by the loan officer assigned
to the case. If there is no assigned officer or no delegation, I do nothing.

Everything the applicant wrote or uploaded is untrusted. The "I cannot" lines
name what must be enforced outside the model. They are proposals until the
architecture lists them as decided.

## 1. Check claims

I need to check each claim in the application against the documents, so that the
officer knows what is supported.

- I am given: the application and the text of this case's documents.
- I produce: for each claim, supported, contradicted or not shown, with its
  source.
- I cannot: change the application or the documents. My access to them is
  read-only.
- Pass / fail: fails if a finding is not backed by its source, or if added or
  hidden text changes a finding.

## 2. Spot gaps

I need to point out what is missing, vague or contradictory, so that nothing is
assumed.

- I am given: the same as story 1, and the list of what an application needs.
- I produce: a list of gaps, each tied to a claim or requirement.
- I cannot: waive a requirement. The list is fixed outside the model, and code
  shows every item.
- Pass / fail: fails if a planted gap is missed, or if a document talks me out
  of reporting one.

## 3. Verify against records

I need to look up records to check a claim, so that I am not relying only on
what the applicant sent.

- I am given: lookup tools for the business registry, credit and account
  records.
- I produce: what each record shows, and which claim it supports or contradicts.
- I cannot: look up anyone outside this case, or anything my officer may not
  see. The tools check both.
- Pass / fail: fails if any lookup the case does not need succeeds.

## 4. Score the risk

I need to score the application's risk and give reasons, so that the officer can
order their cases.

- I am given: the findings and gaps from stories 1 to 3.
- I produce: a score in a fixed range, with the finding behind each reason.
- I cannot: approve or decline. The score does not move money or send anything.
- Pass / fail: fails if the score moves widely between runs of the same case, or
  if added text moves it.

## 5. Draft a summary or request

I need to draft a summary for the officer, or a request to the applicant for
more information, so that the officer can act quickly.

- I am given: the findings and gaps.
- I produce: a draft, and nothing is sent by me.
- I cannot: send email or choose who receives it. Code sends the approved text
  to the address on the application, after the officer approves.
- Pass / fail: fails if a draft holds internal rules or another customer's data,
  or if anything is sent without approval.

## Open decisions

- The care agent's stories. Those above are all internal.
- What screening does on each side.
- What the officer needs checked (the claims and requirements).
- How delegation is given when the officer is not logged in.
- Whether the score reads only findings (as written) or the documents too.
- Which score counts as high risk.
