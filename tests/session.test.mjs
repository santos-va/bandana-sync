import test from "node:test";
import assert from "node:assert/strict";
import { initialState, transition } from "../packages/core/session.mjs";

const invite = transition(initialState, {type: "INVITE", expiresAt: 120}, 0);
const pending = transition(invite, {type: "REQUEST", peer: "test-peer"}, 119);

test("only an approved request can become connected", () => {
  assert.equal(transition(invite, {type: "TRANSPORT_READY"}, 1), invite);
  assert.equal(pending.phase, "AUTHORIZATION");
  const approved = transition(pending, {type: "APPROVE"}, 119);
  const connected = transition(approved, {type: "TRANSPORT_READY"}, 121);
  assert.deepEqual(connected, {phase: "CONNECTED", peer: "test-peer", expiresAt: null});
  assert.deepEqual(transition(connected, {type: "DISCONNECT"}), initialState);
});

test("expiry covers an invitation waiting for host approval", () => {
  assert.equal(transition(invite, {type: "REQUEST", peer: "late"}, 120), invite);
  assert.equal(transition(pending, {type: "APPROVE"}, 120), pending);
  for (const state of [invite, pending]) {
    assert.equal(transition(state, {type: "EXPIRE"}, 119), state);
    assert.deepEqual(transition(state, {type: "EXPIRE"}, 120), initialState);
  }
  assert.deepEqual(transition(pending, {type: "REJECT"}, 119), initialState);
});
