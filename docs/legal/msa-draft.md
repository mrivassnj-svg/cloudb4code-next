# Master Services Agreement — DRAFT

> **DRAFT — not legal advice. Have a licensed attorney review before use.
> Nothing in this document is binding, reviewed, or in force.**

This is a draft template for the CloudB4Code Bounty Board. It is written
in plain language first so students and small businesses can understand
what it means; the attorney who reviews it should replace the plain
language with enforceable wording for the jurisdiction where the
platform operates.

## 1. Parties and purpose

- **Operator** — the person or organization running the Bounty Board.
- **Client** — the business that submits an anonymous broken-system
  scenario (a "bounty").
- **Fixer** — the student or practitioner who attempts the fix.

The Client describes a broken system. The Fixer attempts to fix it
inside an agreed scope. The Operator runs the board, holds the reward
in escrow, and pays the Fixer only when the fix is verified.

## 2. Free unless fixed

The Client pays nothing unless the fix is verified under Section 7.
No payment is due for an attempted fix, a partial fix, or a fix that
fails verification. The reward is held in escrow by the Operator (or
the Operator's payment provider) from the time the bounty is accepted
until the fix is verified or the bounty is closed without a fix.

## 3. Platform fee and escrow — 15%

When a fix is verified, the reward is split: the Operator keeps 15%
and the Fixer receives 85%. The 15% covers payment processing,
escrow, client acquisition, and administration overhead. The fee is
charged only on a verified fix — there is no fee for an unverified
attempt. The Operator must state the split to both parties before the
Fixer accepts the scope, and the split must match the figure shown on
the bounty.

## 4. Explicit authorization and safe harbor (CFAA)

- Every bounty must carry a written scope (see
  `scope-authorization-template.md`): the accounts, systems, IP
  ranges, and repositories the Fixer may touch, what is in bounds,
  what is out of bounds, and how long the authorization lasts.
- The Client authorizes the Fixer to access only the named systems,
  only in the named ways, only for the named duration. That
  authorization is the Client's permission for the Fixer to do the
  work. Work outside the scope is **not** authorized.
- Safe harbor: work done inside the scope, in good faith, and
  reported as the scope requires is authorized access, and the Client
  agrees not to pursue claims under the Computer Fraud and Abuse Act
  (CFAA) or equivalent unauthorized-access law for that in-scope work.
  The safe harbor does **not** cover work outside the scope, work
  done after the authorization expires, or any access to systems the
  scope does not name.
- If the Fixer finds an unexpected problem, data, or system while
  working, the Fixer must stop, must not explore further, and must
  report it to the Operator. Exploring further is outside the scope
  and outside the safe harbor.
- The Fixer must not access, copy, keep, or share any data beyond
  what the fix requires, and must delete any working copies when the
  bout ends.

## 5. Strict scope enforcement

- The Fixer must accept the scope before attempting the bounty. An
  attempt without an accepted scope is not authorized.
- The Operator may stop a bout, revoke authorization, or close a
  bounty at any time if the Fixer works outside the scope.
- A fix that required out-of-scope work does not count as verified,
  even if the system works afterwards.
- The Client must keep the scope accurate: if the real system differs
  from the scope, the Client must update it before the Fixer starts,
  or the bout must not start.

## 6. Waiver / hold-harmless

- The Fixer works at their own risk. The Client and the Operator are
  not liable for harm the Fixer causes to themselves, their own
  equipment, or their own data while doing the work.
- The Client agrees to hold the Fixer harmless for in-scope work done
  in good faith — including accidental, non-negligent disruption
  caused while following the scope — except for wilful misconduct or
  work outside the scope.
- The Fixer agrees to hold the Client and the Operator harmless for
  the Fixer's own out-of-scope actions.

## 7. Fixes provided "as-is" — no ongoing warranties

- A verified fix is provided **as-is**. The Fixer makes no ongoing
  warranty that the fix will keep working, that the system will stay
  fixed, or that no other problem exists.
- Verification means the agreed checks passed at the time of
  verification. It is not a promise about the future.
- The Client is responsible for testing the fix in their own
  environment before relying on it, and for keeping backups.

## 8. Limitation of liability and indemnification

- Neither the Operator nor the Fixer is liable for indirect,
  incidental, or consequential damages (lost profits, lost data,
  business interruption) arising from a bounty, even if told such
  damages were possible.
- The Operator's total liability for any one bounty is limited to the
  platform fee received for that bounty.
- The Fixer's total liability for any one bounty is limited to the
  reward received for that bounty.
- Each party indemnifies the others against claims arising from its
  own breach of this agreement, its own out-of-scope work, or its own
  unlawful conduct.

## 9. Verification and payment

- A fix is verified when the agreed checks pass: for bounties with a
  runnable lab, the live check must pass; for bounties without one,
  the checklist must be complete, and the result is labelled
  self-attested, not live-verified.
- On verification, the Operator releases the escrowed reward: 85% to
  the Fixer, 15% kept as the platform fee.
- If no fix is verified before the bounty closes, the escrowed reward
  returns to the Client and no fee is charged.

## 10. Anonymity

- The Client's identity is not shown to the Fixer. Bounties carry an
  anonymous id, a region, and a system description — no company
  names, people, addresses, or account identifiers.
- The Fixer must not try to identify the Client, and must not use
  anything learned during a bout to identify or contact them.

## 11. Insurance — real policies the operator must buy

- Errors and omissions (E&O) insurance, cyber insurance, and
  commercial general liability insurance are **real policies the
  Operator must buy**. The app cannot provide them, and this draft
  does not provide them.
- The Operator must hold those policies before real businesses submit
  live problems or real money moves, and must be able to show proof
  of coverage to Clients on request.
- Until those policies are in force, bounties must use seeded or
  practice scenarios only — no live business systems, no real money.

## 12. Governing law, changes, and review

- Governing law and dispute resolution are to be filled in by the
  reviewing attorney for the Operator's jurisdiction.
- This agreement may only be changed in writing, signed by the
  Operator and the affected party.
- **This document is a draft. It is not legal advice, has not been
  reviewed by a licensed attorney, and creates no binding obligation
  until reviewed, completed, and signed.**
