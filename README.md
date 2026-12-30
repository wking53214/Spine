# Spine

The hand-offs of the evidence spine, as a library. One document goes through five repositories, in order:

| hop | what it does with the document |
|---|---|
| HERALD | reads it and extracts claims, judging the document first and then each claim |
| TIE | records HERALD's signed export as evidence, and refuses an export that was changed |
| Conservation_Kernel | judges a root artifact built from that evidence before it becomes ancestry |
| Governance_Gateway | judges the artifact at its admission door |
| CCC | judges the attempt to take the document into its store |

Each of the five repositories is tested alone and none imports another. Spine itself also imports CNS (`cns_composition.super_gate.Judged`, in `spine/ccc.py` and `spine/readers.py`), a sixth pin in `pyproject.toml`. What no single suite can see is the seams: whether the
evidence that reaches the kernel is the evidence TIE produced, and whether the artifact at the gateway and the attempt
at CCC are about the document HERALD read. **Spine imports them together** and says how one hop's
output becomes the next hop's input. CNS's chain script (`chains/evidence_spine.py`) also imports all five. It is being moved onto
these steps and the five readings, run at a Spine commit CNS pins (the CNS change follows this one). The rules they
hold are locked in `tests/test_policy.py`. No production caller of Spine exists yet.

## Role within the ≡TACK stack

- **Depends on.** The five hop repositories and CNS, each pinned to an exact commit or tag in `pyproject.toml` (INSPECTED 2026-12-09, CNS 2026-12-23): HERALD `bd2908d`, TIE `5465268`, Conservation_Kernel `32e6a19`, Governance_Gateway `1e9a064`, CCC `f1710d6`, CNS `v4.5.1`. Python 3.11 or newer.
- **Depended on by.** Declared, not verified: CNS's README says Spine ships the library functions of the evidence spine. No other consumer was found.
- **How verified.** `pytest -q` runs 43 tests against the real repositories at those pins (EXECUTED 2026-12-09, Python 3.13, 43 passed). CI (`.github/workflows/tests.yml`) runs the same on Python 3.11 and 3.12 with a non-editable install; it was not run here.
- **Library, not a service.** There is no server, command line or running process in this repository.

## What is here

| module | hand-off |
|---|---|
| `spine.evidence` | TIE evidence to kernel objects: `kernel_root`, `kernel_evidence`, `tie_evidence_guard` (which returns a `TieEvidenceGuard`), `tie_detail` |
| `spine.door` | a kernel root to the artifact the gateway judges: `door` |
| `spine.ccc` | the document to the attempt CCC judges: `ccc_ingest`, and which CCC writes carry a document: `WRITES_A_DOCUMENT`, `WRITES_NO_DOCUMENT`, `reads_write`, `binds_write`, `ccc_gated_doors`, `ccc_doors_all_named` |
| `spine.readers` | `SEATS`, `READERS` and `BINDINGS`: which document each seat's candidate is about, and what its verdict is bound to |

## What is not here, on purpose

Spine holds **no key and no policy**.

- The kernel's root guard and the gateway's authority are **required arguments with no default**
  (`kernel_root(..., root_guard=)`, `door(..., authority=)`). Spine never builds an unguarded kernel and never mints an
  authority for anyone. Passing none is a `TypeError`.
- The roster that combines the five verdicts, its required seats, and the permissions that act on its decision are the
  deployment's. Spine supplies the objects each seat judges and the readings that let a roster refuse a decision unless
  every seat judged the same document.
- Evidence is checked against TIE's own record, never against the caller's account of the text: the source hash comes
  from TIE's typed `source_sha256_of`. A record TIE did not produce, one about another source, one with altered
  metadata, or one of another kind is refused.

Spine is not an authority and not an orchestrator. It does not decide whether a document may pass. It supplies what a
roster needs to check that the five gates are being asked about the same document. Spine does not make that check
itself.

Checked 2026-11-18 at the pins of that day (EXECUTED); the pins have moved since, and no test here checks the evidence-free root below. With a root guard that says yes, `kernel_root` builds, and the
kernel registers, a root whose content is a different text from the one TIE verified. That mismatch is caught only by
a roster that compares the seats' readings, as `tests/test_roster.py` does. With no TIE evidence at all, `kernel_root`
still returns a root of one uncited proposition at the default INFERENCE status, and the kernel registers it; the same
root as a FACT is refused.

## Example

The three hand-offs, with the real HERALD and TIE hops from `tests/chain.py` standing in for the upstream steps. Run it from the repository root after `pip install ".[dev]"`, with `PYTHONPATH=tests`:

```python
from chain import INVOICE, herald_read, tie_evidence
from governance_gateway.models import Authority
from spine import ccc_ingest, door, kernel_root

document, gate, claims, export = herald_read()      # HERALD reads the document and signs an export
evidence = tie_evidence(export)                      # TIE takes the export as evidence
kernel, root = kernel_root(evidence, document.source_id, INVOICE,
                           root_guard=lambda artifact: False)   # the deployment's guard; this one refuses
entry = door(root, document.source_id, authority=Authority(actor="a-deployment", grant="read"))
attempt = ccc_ingest(INVOICE, document.source_id)
```

It builds a kernel and a root with one proposition per TIE record (5 in this run), the artifact for the gateway and the attempt for CCC (EXECUTED 2026-12-09). Nothing here asks any gate to decide: that is the deployment's roster.

## Install and test

```
pip install ".[dev]"
pytest -q
```

The five hop repositories are pinned to exact commits in `pyproject.toml` and CNS to the release tag `v4.5.1`, so an install
gets the same code of these six as long as that tag is not moved; moving a pin is a reviewed change. `tests/test_roster.py` feeds Spine's output to the real gates and a real roster and checks the
refusals: another text at CCC, an authority the gateway does not hold, a root built from other words. It runs the roster twice over CCC: once with CCC's two safety opt-outs on, and once built the way a deployment builds it (a write permission and a human verifier, no opt-outs), where the one write the roster judged goes through once and nothing else does. The five commit pins were last moved together on 2026-11-20; the CNS pin was moved on its own to v4.3.0 on 2026-11-29, to v4.4.0 on 2026-12-03 and to v4.5.1 on 2026-12-23. As counted on 2026-12-09 the five commit pins are behind their repositories' main by 10 (HERALD), 19 (TIE), 8 (Conservation_Kernel), 13 (Governance_Gateway) and 8 (CCC) commits. The 43 tests pass in a fresh install at the current pins (EXECUTED 2026-12-09 at `a0e0e74`).

## What this does not prove

That the five repositories are wired into a running service: there is none yet. That the deployment's guard and authority
are good ones: they are the deployment's. The in-process limit stands: code in the same process can reach past a guard;
guards protect callers outside it.
