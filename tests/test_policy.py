"""The rules Spine holds, locked so that loosening one is a change made in review.

CNS's chain script runs these steps at a Spine commit it pins. These tests are the other half of that lock: the pin
says which code CNS runs, and these say what that code must keep doing. Change one only when the rule itself is meant
to change.
"""

from __future__ import annotations

import dataclasses
import datetime

import pytest
from governance_gateway.models import Authority, EpistemicStatus, Scope

import spine.evidence
from chain import INVOICE, herald_read, tie_evidence
from spine import (WRITES_A_DOCUMENT, WRITES_NO_DOCUMENT, TieEvidenceGuard, ccc_ingest, door, kernel_evidence,
                   kernel_root, tie_evidence_guard)


def _evidence():
    document, _, _, export = herald_read()
    return document, tie_evidence(export)


def _say_no(artifact) -> bool:
    return False


def test_the_writes_that_may_carry_a_judged_document_are_exactly_these():
    assert WRITES_A_DOCUMENT == ("ingest", "record")
    assert set(WRITES_NO_DOCUMENT) == {"derive", "infer", "interpret", "record_external_finding", "discover",
                                       "detect_road_sign", "record_road_sign", "attach_evidence", "relate"}
    assert not set(WRITES_A_DOCUMENT) & set(WRITES_NO_DOCUMENT)


def test_the_door_asks_to_read_only_and_claims_no_more_than_an_inference():
    document, evidence = _evidence()
    _, root = kernel_root(evidence, document.source_id, INVOICE, root_guard=_say_no)
    entry = door(root, document.source_id, authority=Authority(actor="a-deployment", grant="read"))
    assert entry.scope is Scope.READ_ONLY
    assert entry.epistemic_status is EpistemicStatus.INFERENCE
    assert set(entry.payload) == {"root", "content_sha256"}
    assert entry.provenance == {"origin": "conservation_kernel", "source_id": document.source_id}


def test_ccc_is_asked_by_a_model_actor_and_nothing_stronger():
    from ccc.models import Actor

    assert ccc_ingest(INVOICE, "doc-1").kwargs["actor"] == Actor.model("herald")


def test_the_kernel_is_built_with_both_guards_and_no_opt_out(monkeypatch):
    built = []
    real = spine.evidence.ConservationKernel

    def capture(**kwargs):
        built.append(kwargs)
        return real(**kwargs)

    monkeypatch.setattr(spine.evidence, "ConservationKernel", capture)
    document, evidence = _evidence()
    kernel_root(evidence, document.source_id, INVOICE, root_guard=_say_no)
    (kwargs,) = built
    assert set(kwargs) == {"root_guard", "evidence_guard", "refuse_inactive_root_evidence"}
    assert kwargs["root_guard"] is _say_no
    assert isinstance(kwargs["evidence_guard"], TieEvidenceGuard)
    assert kwargs["refuse_inactive_root_evidence"] is True


@pytest.mark.parametrize("when", [
    lambda now: (now + datetime.timedelta(hours=1)).isoformat(),  # says it was added in the future
    lambda now: now.replace(tzinfo=None).isoformat(),             # no offset, so it names no moment
    lambda now: "yesterday",                                      # not a time
])
def test_the_guard_refuses_a_record_whose_time_cannot_be_true(when):
    document, evidence = _evidence()
    guard = tie_evidence_guard(evidence, document.source_id)
    genuine = kernel_evidence(evidence[0], "p0")
    assert guard(genuine) is True
    now = datetime.datetime.now(datetime.timezone.utc)
    assert guard(dataclasses.replace(genuine, created_at=when(now))) is False


def test_the_guard_refuses_a_record_tie_verified_against_no_source_text():
    document, evidence = _evidence()
    bare = [dataclasses.replace(record, notes=()) for record in evidence]
    guard = tie_evidence_guard(bare, document.source_id)
    assert guard(kernel_evidence(bare[0], "p0")) is False
