import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import {
  TARGET_REPO,
  applyPromotionPlans,
  eligibleChannels,
  parseJsonl,
  planPromotions,
  runOnce,
  writeRegistryCompareAndSwap,
} from './flywheel-first-ack-promoter.mjs';

const T0 = Date.parse('2026-12-09T01:00:00Z');
const NOW = T0 + 60 * 60 * 1000;
const CHANNEL_ROOT = 'docs/ops/flywheel-comms/channels';

function makeChannel(id, {
  status = 'established',
  name = id.toLowerCase(),
  pending = ['q (onboarding request)'],
  participants = ['muse-vm', 'manus-cue'],
  postClasses = ['onboarding', 'coordination'],
  storeRepo = TARGET_REPO,
  format = 'JSONL append-only {ts, actor, to, channel_id, event, request_id, tags, body}',
} = {}) {
  return {
    id,
    name,
    status,
    store_repo: storeRepo,
    path: `${CHANNEL_ROOT}/${name}.jsonl`,
    format,
    participants: [...participants],
    pending_participants: [...pending],
    scope: `Evidence and onboarding for ${id}.`,
    post_classes: [...postClasses],
    cadence: { 'muse-vm': 'shared Registry-driven watcher; 15-minute polling' },
  };
}

function makePeer(name, channels = ['FLY-017'], status = 'registered', extra = {}) {
  return {
    name,
    status,
    channels: [...channels],
    note: 'Profile note is informational.',
    ...extra,
  };
}

function fixtureRegistry() {
  return {
    updated: '2026-12-09T01:00:00Z',
    channels: [makeChannel('FLY-017')],
    peers: [makePeer('q')],
  };
}

function requestRow({
  channel = 'FLY-017',
  to = 'q',
  requestId = `${channel}:${to}:20261209-01`,
  ts = new Date(T0).toISOString(),
  actor = 'manus-cue',
  tags = ['onboarding', 'first_ack', 'request'],
} = {}) {
  return {
    ts,
    actor,
    to,
    channel_id: channel,
    event: 'onboarding',
    request_id: requestId,
    tags,
    body: `⌖channel=${channel} ∧ request=${requestId} ▶post first ACK in this lane ⤵state=pending`,
  };
}

function ackRow({
  channel = 'FLY-017',
  from = 'q',
  to = 'manus-cue',
  requestId = `${channel}:q:20261209-01`,
  ts = new Date(T0 + 30_000).toISOString(),
  tags = ['onboarding', 'first_ack', 'ack'],
  body = 'ACK: I read the channel protocol and accept this lane.',
} = {}) {
  return {
    ts,
    actor: from,
    to,
    channel_id: channel,
    event: 'onboarding',
    request_id: requestId,
    tags,
    body,
  };
}

function makeIo(registry, stores) {
  let current = structuredClone(registry);
  let writes = 0;
  let registryReads = 0;
  const channelReads = [];
  const channelHeads = [];
  const readRegistry = async () => {
    registryReads++;
    return { registry: structuredClone(current), sha: `sha-${registryReads}`, head_sha: `head-${registryReads}` };
  };
  const readChannel = async (channel, headSha) => {
    channelReads.push(channel.id);
    channelHeads.push([channel.id, headSha]);
    const rows = stores[channel.id];
    if (!Array.isArray(rows)) throw new Error(`Missing fixture store for ${channel.id}`);
    return structuredClone(rows);
  };
  const writeRegistry = async ({ registry, sha, head_sha, promotions }) => {
    writes++;
    assert.equal(sha, `sha-${registryReads}`, 'write uses the freshest Registry blob SHA');
    assert.equal(head_sha, `head-${registryReads}`, 'write is based on the snapshot master head');
    current = structuredClone(registry);
    return { promotions: promotions.map(item => item.peer) };
  };
  return {
    readRegistry,
    readChannel,
    writeRegistry,
    current: () => structuredClone(current),
    writes: () => writes,
    registryReads: () => registryReads,
    channelReads: () => [...channelReads],
    channelHeads: () => [...channelHeads],
  };
}

test('eligible channels include active in-repo JSONL lanes and exclude retired, external, and unadmitted lanes', () => {
  const registry = fixtureRegistry();
  registry.channels.push(
    makeChannel('FLY-006', { status: 'retired' }),
    makeChannel('FLY-005', { storeRepo: 'timerloggedout-spec/muse-vm-workspace-backup', name: 'cue-comms' }),
    makeChannel('FLY-018', { postClasses: ['design_state'] }),
    makeChannel('FLY-022', { postClasses: ['onboarding'], format: 'JSONL {ts, actor, to, channel_id, event, body}' }),
    makeChannel('FLY-024', { format: 'JSONL append-only {timestamp, actor_id, recipient, channel_id, event_type, request_identifier, tags_payload, body_text}' }),
    makeChannel('FLY-019', { status: 'reserved' }),
    makeChannel('FLY-020', { status: 'proposed', name: 'connector', pending: [] }),
  );
  assert.deepEqual(eligibleChannels(registry).map(channel => channel.id), ['FLY-017']);
});

test('ambiguous Registry channel IDs or JSONL paths fail closed', () => {
  const duplicateId = fixtureRegistry();
  duplicateId.channels.push(makeChannel('FLY-017', { name: 'alternate-store' }));
  assert.throws(() => eligibleChannels(duplicateId), /duplicate channel ID FLY-017/);

  const duplicatePath = fixtureRegistry();
  duplicatePath.channels.push(makeChannel('FLY-020', { name: 'second-store' }));
  duplicatePath.channels[1].path = duplicatePath.channels[0].path;
  assert.throws(() => eligibleChannels(duplicatePath), /duplicate channel store path/);
});

test('pending first ACK on a legacy channel is diagnosed without unsafe watcher enrollment', () => {
  const registry = fixtureRegistry();
  registry.channels[0].pending_participants = [];
  registry.channels[0].post_classes = ['design_state'];
  registry.channels[0].format = 'JSONL {schema, ts, actor, event, pr, findings}';
  registry.peers[0].onboarding = { channels: { 'FLY-017': { first_ack: { state: 'pending' } } } };

  const report = planPromotions(registry, {}, NOW);
  assert.equal(report.channels_checked, 0);
  assert.equal(report.pending_count, 0);
  assert.equal(report.excluded_pending_count, 1);
  assert.equal(report.diagnostics[0].peer, 'q');
  assert.equal(report.diagnostics[0].channel, 'FLY-017');
  assert.equal(report.diagnostics[0].state, 'channel_ineligible_for_watcher');
  assert.match(report.diagnostics[0].reason, /onboarding post class is not admitted/);
  assert.match(report.diagnostics[0].reason, /request\/ACK schema fields missing/);
  assert.deepEqual(report.setup_warnings, [
    'No Registry channel currently admits the first-ACK schema; pending entries remain diagnostic-only.',
  ]);
});

test('promotion requires exact peer, channel, first-ACK tags, request ID, recipient, and request timestamp', () => {
  const registry = fixtureRegistry();
  const request = requestRow();
  const mismatches = [
    ackRow({ from: 'q-copycat' }),
    ackRow({ channel: 'FLY-020' }),
    ackRow({ requestId: 'FLY-017:q:stale' }),
    ackRow({ tags: ['onboarding', 'ack'] }),
    ackRow({ to: 'muse-vm' }),
    ackRow({ ts: new Date(T0 - 1).toISOString() }),
    ackRow({ body: 'First ACK remains pending.' }),
  ];
  for (const mismatch of mismatches) {
    const report = planPromotions(registry, { 'FLY-017': [request, mismatch] }, NOW);
    assert.equal(report.promotions.length, 0, `mismatched ACK was accepted: ${JSON.stringify(mismatch)}`);
  }

  const report = planPromotions(registry, { 'FLY-017': [request, ackRow()] }, NOW);
  assert.equal(report.promotions.length, 1);
  assert.equal(report.promotions[0].peer, 'q');
  assert.equal(report.promotions[0].channel, 'FLY-017');
  assert.equal(report.promotions[0].request_id, request.request_id);
  const reportWithFollowup = planPromotions(registry, {
    'FLY-017': [request, ackRow({ body: 'ACK: Could you send the link?' })],
  }, NOW);
  assert.equal(reportWithFollowup.promotions.length, 1, 'a follow-up request does not cancel the explicit ACK');
});

test('refusal, uncertainty, conditional, and quoted ACK text never promotes a first ACK', () => {
  const registry = fixtureRegistry();
  const request = requestRow();
  const nonAffirmativeBodies = [
    'ACK: I do not accept this lane.',
    'ACK: I cannot confirm.',
    'ACK: I am not sure.',
    'ACK: I might accept this lane later.',
    'ACK: Could accept this lane.',
    'ACK: Should be fine.',
    'ACK: Could you accept this lane?',
    'ACK: Could you send the link? Would be acceptable.',
    'ACK: Could you send the link? Should be fine.',
    'ACK: Could you send the link, would be acceptable.',
    'ACK: I accept this lane if the owner confirms.',
    'ACK: I accept this lane contingent on owner approval.',
    'ACK: I accept this lane once the owner approves.',
    'ACK: I accept this lane depending on the approval.',
    'ACK: I accept this lane as long as the owner approves.',
    'ACK: I accept this lane, but I am not joining.',
    'ACK: “I accept this lane.”',
    'The quoted reply was "ACK: I accept this lane."',
    '> ACK: I accept this lane.',
    '"ACK: I accept this lane."',
    'ACK:\n> I accept this lane.',
  ];

  for (const body of nonAffirmativeBodies) {
    const report = planPromotions(registry, { 'FLY-017': [request, ackRow({ body })] }, NOW);
    assert.equal(report.promotions.length, 0, `non-affirmative ACK was accepted: ${body}`);
  }
});

test('the latest timestamped request and its exact request ID govern promotion', () => {
  const registry = fixtureRegistry();
  const older = requestRow({ requestId: 'FLY-017:q:old', ts: new Date(T0).toISOString() });
  const latest = requestRow({ requestId: 'FLY-017:q:latest', ts: new Date(T0 + 10_000).toISOString() });
  const oldAck = ackRow({ requestId: older.request_id, ts: new Date(T0 + 20_000).toISOString() });
  const blocked = planPromotions(registry, { 'FLY-017': [older, latest, oldAck] }, NOW);
  assert.equal(blocked.promotions.length, 0);
  const exactAck = ackRow({ requestId: latest.request_id, ts: latest.ts });
  const accepted = planPromotions(registry, { 'FLY-017': [older, latest, oldAck, exactAck] }, NOW);
  assert.equal(accepted.promotions.length, 1);
  assert.equal(accepted.promotions[0].request_id, latest.request_id);
});

test('one shared invocation scans multiple eligible Registry channels and skips retired FLY-006', async () => {
  const registry = fixtureRegistry();
  registry.channels.push(
    makeChannel('FLY-020', { name: 'devpost-mcp-connector', pending: ['connector-specialist (onboarding)'] }),
    makeChannel('FLY-006', { status: 'retired', name: 'cue-work-comms', pending: ['swarms (historic)'] }),
  );
  registry.peers.push(makePeer('connector-specialist', ['FLY-020']));
  const stores = {
    'FLY-017': [requestRow()],
    'FLY-020': [requestRow({ channel: 'FLY-020', to: 'connector-specialist' })],
  };
  const io = makeIo(registry, stores);
  const report = await runOnce({ ...io, apply: false, nowMs: NOW });
  assert.equal(report.pending_count, 2);
  assert.equal(report.channels_checked, 2);
  assert.deepEqual(io.channelReads().sort(), ['FLY-017', 'FLY-020']);
  assert.equal(io.registryReads(), 1);

  const workflow = readFileSync(new URL('../../.github/workflows/flywheel-first-ack-promoter.yml', import.meta.url), 'utf8');
  assert.match(workflow, /push:/);
  assert.match(workflow, /paths:/);
  assert.match(workflow, /schedule:/);
  assert.doesNotMatch(workflow, /\bmatrix\s*:/i);
  assert.match(workflow, /scripts\/ops\/flywheel-first-ack-promoter\.mjs/);
});

test('collision-screen hold blocks a qualifying ACK without promoting the peer', () => {
  const registry = fixtureRegistry();
  registry.channels[0].pending_participants = ['swarms (collision hold)'];
  registry.peers = [makePeer('swarms', ['FLY-017'], 'ONBOARDING PENDING', {
    note: 'COLLISION FLAG: screen before any promotion.',
  })];
  const rows = [
    requestRow({ to: 'swarms', requestId: 'FLY-017:swarms:20261209-01' }),
    ackRow({ from: 'swarms', requestId: 'FLY-017:swarms:20261209-01' }),
  ];
  const report = planPromotions(registry, { 'FLY-017': rows }, NOW);
  assert.equal(report.promotions.length, 0);
  assert.equal(report.blocked[0].state, 'blocked_collision_screen');
});

test('batched Registry update records first ACK separately from round-trip, cadence, and channel status', () => {
  const registry = fixtureRegistry();
  registry.channels[0].status = 'proposed';
  registry.peers[0].status = 'ONBOARDING PENDING - channel ACK owed';
  registry.peers[0].onboarding = { channels: { 'FLY-017': { reader_cadence: { state: 'pending' } } } };
  const rows = [requestRow(), ackRow()];
  const report = planPromotions(registry, { 'FLY-017': rows }, NOW);
  const updated = applyPromotionPlans(registry, report.promotions);
  const peer = updated.peers[0];
  const channel = updated.channels[0];

  assert.equal(peer.status, 'registered');
  assert.deepEqual(channel.participants, ['muse-vm', 'manus-cue', 'q']);
  assert.deepEqual(channel.pending_participants, []);
  assert.equal(peer.onboarding.channels['FLY-017'].first_ack.state, 'verified');
  assert.equal(peer.onboarding.channels['FLY-017'].channel_round_trip.state, 'pending');
  assert.equal(peer.onboarding.channels['FLY-017'].reader_cadence.state, 'pending');
  assert.equal(channel.status, 'proposed', 'ACK evidence does not establish the channel or cadence');
  assert.equal(registry.channels[0].participants.includes('q'), false, 'the original Registry stays unchanged');
});

test('registered peer joining another channel keeps global status and earlier reader proof', () => {
  const registry = fixtureRegistry();
  registry.channels[0].pending_participants = ['connector-specialist (onboarding)'];
  registry.peers = [makePeer('connector-specialist', ['FLY-017', 'FLY-020'], 'registered', {
    onboarding: { channels: { 'FLY-020': { reader_cadence: { state: 'verified', receipt: 'peer-provided proof' } } } },
  })];
  const request = requestRow({ to: 'connector-specialist' });
  const ack = ackRow({ from: 'connector-specialist', requestId: request.request_id });
  const report = planPromotions(registry, { 'FLY-017': [request, ack] }, NOW);
  const updated = applyPromotionPlans(registry, report.promotions);
  assert.equal(updated.peers[0].status, 'registered');
  assert.equal(updated.peers[0].onboarding.channels['FLY-020'].reader_cadence.state, 'verified');
  assert.ok(updated.channels[0].participants.includes('connector-specialist'));
});

test('apply mode re-reads fresh Registry and stores, batches one write, and reruns idempotently', async () => {
  const registry = fixtureRegistry();
  const io = makeIo(registry, { 'FLY-017': [requestRow(), ackRow()] });
  const first = await runOnce({ ...io, apply: true, nowMs: NOW });
  assert.deepEqual(first.applied, ['q@FLY-017']);
  assert.equal(io.writes(), 1);
  assert.equal(io.registryReads(), 2);
  assert.deepEqual(io.channelReads(), ['FLY-017', 'FLY-017']);
  assert.deepEqual(io.channelHeads(), [['FLY-017', 'head-1'], ['FLY-017', 'head-2']]);
  const second = await runOnce({ ...io, apply: true, nowMs: NOW });
  assert.equal(second.promotions.length, 0);
  assert.equal(io.writes(), 1);
});

test('JSONL parser rejects malformed input and preserves valid onboarding fields', () => {
  assert.throws(() => parseJsonl('{bad json}\n'), /Malformed JSONL at logical line 1/);
  const rows = parseJsonl(`${JSON.stringify(requestRow())}\n`);
  assert.equal(rows[0].request_id, 'FLY-017:q:20261209-01');
  assert.equal(rows[0].channel_id, 'FLY-017');
  assert.deepEqual(rows[0].tags, ['onboarding', 'first_ack', 'request']);
  assert.deepEqual(parseJsonl(''), []);
});

test('Registry writer advances master with a non-forced compare-and-swap commit', async () => {
  const calls = [];
  const replies = [
    { sha: 'head-sha', tree: { sha: 'base-tree' } },
    { sha: 'registry-blob' },
    { sha: 'next-tree' },
    { sha: 'next-commit' },
    { ref: 'refs/heads/master', object: { sha: 'head-sha' } },
    { ref: 'refs/heads/master', object: { sha: 'next-commit' } },
  ];
  const fetchImpl = async (url, options = {}) => {
    calls.push({ url, options });
    return { ok: true, json: async () => replies.shift() };
  };

  await writeRegistryCompareAndSwap({
    token: 'test-token',
    headSha: 'head-sha',
    registry: { updated: '2026-12-09T01:00:00Z' },
    promotions: [{ peer: 'q', channel: 'FLY-017' }],
    fetchImpl,
    apiBase: 'https://api.example',
  });

  assert.equal(calls.length, 6);
  assert.deepEqual(JSON.parse(calls[3].options.body).message.split('\n'), [
    '⌖scope=FWA-001',
    '▶action=register verified first ACKs',
    '⊗constraint=preserve round-trip ∧ reader cadence ∧ channel status',
    '⤵peers=q@FLY-017',
    '~state=Registry updated',
    'Implements: FWA-001',
    '[skip render]',
  ]);
  assert.equal(JSON.parse(calls[3].options.body).parents[0], 'head-sha');
  assert.match(calls[4].url, /\/git\/ref\/heads\/master$/);
  assert.match(calls[5].url, /\/git\/refs\/heads\/master$/);
  assert.deepEqual(JSON.parse(calls[5].options.body), { sha: 'next-commit', force: false });
});

test('Registry writer refuses a master head movement during compare-and-swap', async () => {
  const replies = [
    { sha: 'head-sha', tree: { sha: 'base-tree' } },
    { sha: 'registry-blob' },
    { sha: 'next-tree' },
    { sha: 'next-commit' },
    { ref: 'refs/heads/master', object: { sha: 'head-sha' } },
  ];
  const fetchImpl = async () => {
    const data = replies.shift();
    return data
      ? { ok: true, json: async () => data }
      : { ok: false, status: 422, json: async () => ({ message: 'non-fast-forward' }) };
  };

  await assert.rejects(() => writeRegistryCompareAndSwap({
    token: 'test-token',
    headSha: 'head-sha',
    registry: { updated: '2026-12-09T01:00:00Z' },
    promotions: [{ peer: 'q', channel: 'FLY-017' }],
    fetchImpl,
    apiBase: 'https://api.example',
  }), /HTTP 422/);
});

test('Registry writer reports safe bounded method, path, status, and API message diagnostics', async () => {
  const fetchImpl = async () => ({
    ok: false,
    status: 403,
    json: async () => ({ message: 'Resource not accessible by integration' }),
  });
  await assert.rejects(() => writeRegistryCompareAndSwap({
    token: 'test-token',
    headSha: 'head-sha',
    registry: { updated: '2026-12-09T01:00:00Z' },
    promotions: [{ peer: 'q', channel: 'FLY-017' }],
    fetchImpl,
    apiBase: 'https://api.example',
  }), error => {
    assert.match(error.message, /GET \/repos\/timerloggedout-spec\/termux-monorepo\/git\/commits\/head-sha HTTP 403/);
    assert.match(error.message, /Resource not accessible by integration/);
    assert.doesNotMatch(error.message, /test-token|Authorization|Bearer/);
    return true;
  });
});

test('Registry writer aborts when master has moved before the compare-and-swap update', async () => {
  const replies = [
    { sha: 'head-sha', tree: { sha: 'base-tree' } },
    { sha: 'registry-blob' },
    { sha: 'next-tree' },
    { sha: 'next-commit' },
    { ref: 'refs/heads/master', object: { sha: 'newer-master' } },
  ];
  const calls = [];
  const fetchImpl = async (url, options = {}) => {
    calls.push({ url, options });
    const data = replies.shift();
    return { ok: true, json: async () => data };
  };

  await assert.rejects(() => writeRegistryCompareAndSwap({
    token: 'test-token',
    headSha: 'head-sha',
    registry: { updated: '2026-12-09T01:00:00Z' },
    promotions: [{ peer: 'q', channel: 'FLY-017' }],
    fetchImpl,
    apiBase: 'https://api.example',
  }), /Master head moved before compare-and-swap/);
  assert.equal(calls.length, 5, 'writer stops before the ref update when the exact head changed');
});
