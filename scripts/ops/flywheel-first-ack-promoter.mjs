import { appendFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

export const TARGET_REPO = 'timerloggedout-spec/termux-monorepo';
export const REGISTRY_PATH = 'docs/ops/flywheel-comms/REGISTRY.json';
export const REGISTRY_REF = 'master';
export const OVERDUE_AFTER_MS = 24 * 60 * 60 * 1000;

const ACTIVE_STATUSES = new Set(['proposed', 'mandatory', 'established', 'active']);
const REQUIRED_REQUEST_TAGS = ['onboarding', 'first_ack', 'request'];
const REQUIRED_ACK_TAGS = ['onboarding', 'first_ack', 'ack'];
const NON_AFFIRMATIVE_ACK = new RegExp([
  String.raw`\b(?:no|not|never|cannot|can't|can not|couldn't|could not|won't|will not|wouldn't|would not|don't|do not|doesn't|does not|didn't|did not|isn't|is not|aren't|are not|wasn't|was not|weren't|were not|unable|refuse|decline|reject|disagree|unsure|uncertain|not yet|not sure|not confirmed|not ready|unclear)\b`,
  String.raw`\b(?:maybe|perhaps|possibly|probably|likely|later)\b`,
  String.raw`\b(?:i|we)\s+(?:might|may|could|should|would|think|guess|hope|consider)\b`,
  String.raw`\b(?:conditional|contingent(?:\s+(?:on|upon))?|dependent\s+on|depending\s+on|depends?\s+on|provided(?:\s+that)?|subject\s+to|assuming|only\s+if|if|unless|once|upon|pending|awaiting|until|when|before|after|in\s+case|conditioned\s+on|on\s+condition|as\s+long\s+as|so\s+long\s+as)\b`,
].join('|'), 'i');
const MODAL_UNCERTAINTY = /\b(?:might|may|could|should|would)\b/i;
const POLITE_FOLLOWUP_REQUEST = /^(?:could|would)\s+you\s+(?:please\s+)?(?:send|share|provide|forward|attach|include|point|explain|clarify)\b[^.!?\r\n]*[?!.]?\s*$/i;
const CHANNEL_ROOT = 'docs/ops/flywheel-comms/channels/';

function fail(message) {
  throw new Error(message);
}

function identity(value) {
  return typeof value === 'string'
    ? value.normalize('NFKC').trim().replace(/^@/, '').toLocaleLowerCase('en-US')
    : '';
}

function aliasesFor(peer) {
  return [...new Set([peer?.name, ...(Array.isArray(peer?.aliases) ? peer.aliases : [])]
    .map(identity).filter(Boolean))];
}

function pendingStatus(peer) {
  return typeof peer?.status === 'string' && /onboarding\s+pending/i.test(peer.status);
}

function pendingName(entry) {
  if (typeof entry !== 'string') return '';
  const match = entry.trim().match(/^(.+?)\s*\(/);
  return (match ? match[1] : entry).trim();
}

function timestamp(value) {
  if (typeof value !== 'string') return null;
  const parsed = Date.parse(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function hasTags(row, required) {
  if (!Array.isArray(row?.tags)) return false;
  const tags = new Set(row.tags.map(identity).filter(Boolean));
  return required.every(tag => tags.has(tag));
}

function explicitAckBody(value) {
  if (typeof value !== 'string') return false;
  let text = value.trim();
  const arrow = text.search(/(?:→|->)/u);
  if (arrow >= 0 && arrow < 180) text = text.slice(arrow + (text[arrow] === '→' ? 1 : 2)).trim();
  if (/^(?:>|["“‘`])/u.test(text)) return false;
  text = text.replace(/^[\s:,.!—-]+/, '');
  const ackLead = /^(?:ack(?:nowledged|nowledgement|nowledgment)?|received|noted|confirmed|roger|copy|got\s+it)\b/i.exec(text);
  const personalAckLead = /^(?:i|we)\s+(?:acknowledge(?:d)?|confirm(?:ed)?|received)\b/i.exec(text);
  const lead = ackLead ?? personalAckLead;
  if (!lead) return false;

  const remainder = text.slice(lead[0].length).replace(/^[\s:,.!—-]+/, '');
  const quotedOrBlockquoted = /["“”‘’`]/u.test(remainder) || /(?:^|[^A-Za-z])'[^']*'/u.test(remainder) || /(?:^|\n)\s*>/u.test(remainder);
  const modalCount = (remainder.match(/\b(?:might|may|could|should|would)\b/gi) ?? []).length;
  const politeRequestOnly = POLITE_FOLLOWUP_REQUEST.test(remainder) && modalCount === 1;
  const uncertainModal = MODAL_UNCERTAINTY.test(remainder) && !politeRequestOnly;
  if (NON_AFFIRMATIVE_ACK.test(remainder) || uncertainModal || quotedOrBlockquoted) return false;
  return true;
}

function channelStorePath(channel) {
  if (typeof channel?.path !== 'string') return null;
  const match = channel.path.match(/^(docs\/ops\/flywheel-comms\/channels\/[A-Za-z0-9_.-]+\.jsonl)\b/i);
  if (!match || match[1].includes('..')) return null;
  return match[1];
}

function eligibilityReasons(channel) {
  const reasons = [];
  const status = String(channel?.status || '').trim().toLowerCase();
  if (!ACTIVE_STATUSES.has(status)) reasons.push(`inactive lifecycle status=${status || 'missing'}`);
  if (channel?.store_repo !== TARGET_REPO) reasons.push('store is outside the target repository');
  if (!channelStorePath(channel)) reasons.push('store path is unsafe or not an in-repository JSONL channel');
  const classes = Array.isArray(channel?.post_classes) ? channel.post_classes.map(identity) : [];
  if (!classes.includes('onboarding')) reasons.push('onboarding post class is not admitted');
  const format = identity(channel?.format);
  const requiredFields = ['ts', 'actor', 'to', 'channel_id', 'event', 'request_id', 'tags', 'body'];
  const schemaMatch = format.match(/\bjsonl\b[\s\S]*?\{([^{}]*)\}/i);
  if (!schemaMatch) {
    reasons.push('channel format does not declare a JSONL object schema');
  } else {
    const fields = new Set(schemaMatch[1].split(/[\s,]+/).map(field => field.replace(/[^a-z0-9_].*$/i, '')).filter(Boolean));
    const missingFields = requiredFields.filter(field => !fields.has(field));
    if (missingFields.length) reasons.push(`request/ACK schema fields missing: ${missingFields.join(', ')}`);
  }
  return reasons;
}

function validateUniqueChannelKeys(registry) {
  const ids = new Set();
  const paths = new Set();
  for (const channel of registry.channels) {
    const id = identity(channel?.id);
    if (id && ids.has(id)) fail(`Registry has duplicate channel ID ${channel.id}`);
    if (id) ids.add(id);
    const rawPath = typeof channel?.path === 'string' ? channel.path.trim() : '';
    const path = channelStorePath(channel) ?? rawPath;
    const normalizedPath = path.toLocaleLowerCase('en-US');
    if (normalizedPath && paths.has(normalizedPath)) fail(`Registry has duplicate channel store path ${path}`);
    if (normalizedPath) paths.add(normalizedPath);
  }
}

export function parseJsonl(text) {
  if (typeof text !== 'string') fail('Channel content was not text');
  const rows = [];
  const lines = text.split(/\r?\n/);
  for (let index = 0; index < lines.length; index++) {
    if (!lines[index].trim()) continue;
    let row;
    try {
      row = JSON.parse(lines[index]);
    } catch {
      fail(`Malformed JSONL at logical line ${rows.length + 1}`);
    }
    if (!row || typeof row !== 'object' || Array.isArray(row)) {
      fail(`Invalid JSONL row at logical line ${rows.length + 1}`);
    }
    rows.push({ ...row, __line: index + 1 });
  }
  return rows;
}

export function eligibleChannels(registry) {
  if (!registry || !Array.isArray(registry.channels)) fail('Registry has no channels array');
  if (!Array.isArray(registry.peers)) fail('Registry has no peers array');
  validateUniqueChannelKeys(registry);
  return registry.channels.filter(channel => {
    return eligibilityReasons(channel).length === 0 &&
      Array.isArray(channel.pending_participants) &&
      channel.pending_participants.length > 0;
  });
}

function unsupportedPendingDiagnostics(registry, eligible) {
  const eligibleIds = new Set(eligible.map(channel => channel.id));
  const diagnostics = [];
  const seen = new Set();
  for (const channel of registry.channels) {
    if (!channel?.id || eligibleIds.has(channel.id)) continue;
    const pendingNames = new Set();
    for (const entry of Array.isArray(channel.pending_participants) ? channel.pending_participants : []) {
      const name = pendingName(entry);
      if (name) pendingNames.add(name);
    }
    for (const peer of registry.peers) {
      const enrollment = peer?.onboarding?.channels?.[channel.id];
      if (identity(enrollment?.first_ack?.state) === 'pending' &&
          Array.isArray(peer.channels) && peer.channels.includes(channel.id)) {
        pendingNames.add(peer.name);
      }
    }
    for (const name of pendingNames) {
      const key = `${channel.id}:${identity(name)}`;
      if (seen.has(key)) continue;
      seen.add(key);
      const reasons = eligibilityReasons(channel);
      if (!reasons.length) reasons.push('peer first-ACK state is absent from the channel pending roster');
      diagnostics.push({
        peer: name,
        channel: channel.id,
        state: 'channel_ineligible_for_watcher',
        reason: reasons.join('; '),
      });
    }
  }
  return diagnostics;
}

function requestsFor(rows, channel, peerAliases) {
  const channelParticipants = new Set((Array.isArray(channel.participants) ? channel.participants : []).map(identity));
  const requests = [];
  for (const row of rows) {
    if (row.channel_id !== channel.id || identity(row.event) !== 'onboarding') continue;
    if (!hasTags(row, REQUIRED_REQUEST_TAGS)) continue;
    if (typeof row.actor !== 'string' || !channelParticipants.has(identity(row.actor))) continue;
    if (peerAliases.includes(identity(row.actor)) || typeof row.to !== 'string' || !peerAliases.includes(identity(row.to))) continue;
    if (typeof row.request_id !== 'string' || !row.request_id.trim()) continue;
    const ms = timestamp(row.ts);
    if (ms === null) continue;
    requests.push({ actor: row.actor, to: row.to, request_id: row.request_id, ts: row.ts, ms, line: row.__line });
  }
  return requests;
}

function latestRequest(rows, channel, peerAliases) {
  const requests = requestsFor(rows, channel, peerAliases);
  if (!requests.length) return null;
  requests.sort((a, b) => a.ms - b.ms || String(a.request_id).localeCompare(String(b.request_id)));
  const latestMs = requests.at(-1).ms;
  const atLatest = requests.filter(request => request.ms === latestMs);
  const ids = new Set(atLatest.map(request => request.request_id));
  if (ids.size !== 1) return { ambiguous: true, ts: atLatest[0].ts };
  return atLatest.at(-1);
}

function ackFor(rows, channel, peerAliases, request) {
  if (!request || request.ambiguous) return null;
  for (const row of rows) {
    if (row.channel_id !== channel.id || identity(row.event) !== 'onboarding') continue;
    if (!hasTags(row, REQUIRED_ACK_TAGS)) continue;
    if (typeof row.actor !== 'string' || !peerAliases.includes(identity(row.actor))) continue;
    if (typeof row.to !== 'string' || identity(row.to) !== identity(request.actor)) continue;
    if (row.request_id !== request.request_id || !explicitAckBody(row.body)) continue;
    const ms = timestamp(row.ts);
    if (ms === null || ms < request.ms) continue;
    return { from: row.actor, to: row.to, ts: row.ts, line: row.__line, request_id: row.request_id };
  }
  return null;
}

function collisionHold(peer) {
  const note = typeof peer?.note === 'string' ? peer.note : '';
  return /COLLISION FLAG/i.test(note) && /screen before any promotion/i.test(note);
}

function registryPeersFor(registry, channel, name) {
  const target = identity(name);
  return registry.peers.filter(peer => peer &&
    aliasesFor(peer).includes(target) &&
    Array.isArray(peer.channels) && peer.channels.includes(channel.id));
}

export function planPromotions(registry, stores, nowMs = Date.now()) {
  if (!stores || typeof stores !== 'object' || Array.isArray(stores)) fail('Channel stores must be keyed by channel ID');
  const channels = eligibleChannels(registry);
  const diagnostics = unsupportedPendingDiagnostics(registry, channels);
  const promotions = [];
  const blocked = [];
  let pendingCount = 0;
  const excludedPendingCount = diagnostics.length;
  const setupWarnings = channels.length === 0
    ? ['No Registry channel currently admits the first-ACK schema; pending entries remain diagnostic-only.']
    : [];

  for (const channel of channels) {
    const rows = stores[channel.id];
    if (!Array.isArray(rows)) fail(`Channel rows are unavailable for ${channel.id}`);
    const pending = channel.pending_participants;
    pendingCount += pending.length;
    const seen = new Set();

    for (const entry of pending) {
      const name = pendingName(entry);
      const pendingIdentity = identity(name);
      if (!pendingIdentity) {
        const item = { peer: String(entry), channel: channel.id, state: 'blocked_registry_identity', reason: 'Pending participant has no usable identity.' };
        blocked.push(item);
        diagnostics.push(item);
        continue;
      }
      if (seen.has(pendingIdentity)) {
        const item = { peer: name, channel: channel.id, state: 'blocked_duplicate_pending', reason: 'The channel has multiple pending entries for this identity.' };
        blocked.push(item);
        diagnostics.push(item);
        continue;
      }
      seen.add(pendingIdentity);

      const matches = registryPeersFor(registry, channel, name);
      if (matches.length !== 1) {
        const item = { peer: name, channel: channel.id, state: 'blocked_registry_identity', reason: 'Exactly one Registry peer assigned to this channel is required.' };
        blocked.push(item);
        diagnostics.push(item);
        continue;
      }
      const peer = matches[0];
      const aliases = aliasesFor(peer);
      const request = latestRequest(rows, channel, aliases);
      if (!request) {
        const state = request?.ambiguous ? 'blocked_ambiguous_request' : 'request_missing';
        const item = { peer: peer.name, channel: channel.id, state, request_ts: request?.ts ?? null };
        if (state.startsWith('blocked_')) blocked.push(item);
        diagnostics.push(item);
        continue;
      }
      if (request.ambiguous) {
        const item = { peer: peer.name, channel: channel.id, state: 'blocked_ambiguous_request', request_ts: request.ts };
        blocked.push(item);
        diagnostics.push(item);
        continue;
      }

      const ack = ackFor(rows, channel, aliases, request);
      const ageMs = Math.max(0, nowMs - request.ms);
      if (!ack) {
        diagnostics.push({
          peer: peer.name,
          channel: channel.id,
          state: ageMs >= OVERDUE_AFTER_MS ? 'overdue' : 'ack_missing',
          request_ts: request.ts,
          request_id: request.request_id,
        });
        continue;
      }
      if (collisionHold(peer)) {
        const item = { peer: peer.name, channel: channel.id, state: 'blocked_collision_screen', reason: 'Registry note requires the owner collision screen before promotion.', ack };
        blocked.push(item);
        diagnostics.push(item);
        continue;
      }

      const pendingEntries = pending.filter(item => aliases.includes(identity(pendingName(item))));
      const alreadyParticipant = (Array.isArray(channel.participants) ? channel.participants : [])
        .some(nameEntry => aliases.includes(identity(nameEntry)));
      const channelPath = channelStorePath(channel);
      const promotion = {
        peer: peer.name,
        channel: channel.id,
        from_status: peer.status,
        to_status: pendingStatus(peer) ? 'registered' : peer.status,
        request_id: request.request_id,
        request_ts: request.ts,
        request_line: request.line,
        ack,
        store_path: channelPath,
        add_participant_if_absent: alreadyParticipant ? null : peer.name,
        remove_pending_participants: pendingEntries,
      };
      promotions.push(promotion);
      diagnostics.push({
        peer: peer.name,
        channel: channel.id,
        state: 'acknowledged',
        request_ts: request.ts,
        request_id: request.request_id,
        ack,
      });
    }
  }

  return {
    channels_checked: channels.length,
    roster_size: pendingCount,
    pending_count: pendingCount,
    excluded_pending_count: excludedPendingCount,
    setup_warnings: setupWarnings,
    promotions,
    blocked,
    diagnostics,
  };
}

export function applyPromotionPlans(registry, promotions) {
  const updated = structuredClone(registry);
  const peers = updated.peers;
  for (const promotion of promotions) {
    const channelMatches = updated.channels.filter(channel => channel?.id === promotion.channel);
    if (channelMatches.length !== 1) fail(`Registry changed or has an ambiguous channel for ${promotion.channel}`);
    const channel = channelMatches[0];
    if (!eligibleChannels({ channels: [channel], peers }).length) fail(`Refusing update for inactive or unadmitted channel ${promotion.channel}`);
    const matches = registryPeersFor(updated, channel, promotion.peer);
    if (matches.length !== 1) fail(`Registry changed or has an ambiguous peer identity for ${promotion.peer}`);
    const peer = matches[0];
    if (collisionHold(peer)) fail(`Collision-screen hold appeared for ${promotion.peer}; refusing promotion`);
    if (!Array.isArray(channel.pending_participants) || !channel.pending_participants.some(entry =>
      aliasesFor(peer).includes(identity(pendingName(entry))))) {
      fail(`Pending channel enrollment changed for ${promotion.peer} on ${promotion.channel}`);
    }
    if (!Array.isArray(peer.channels) || !peer.channels.includes(channel.id)) fail(`Peer channel assignment changed for ${promotion.peer}`);
    if (!promotion.request_id || promotion.ack?.request_id !== promotion.request_id) fail(`Request/ACK identity mismatch for ${promotion.peer}`);

    if (pendingStatus(peer)) peer.status = 'registered';
    if (!Array.isArray(channel.participants)) channel.participants = [];
    const aliases = aliasesFor(peer);
    if (!channel.participants.some(name => aliases.includes(identity(name)))) channel.participants.push(peer.name);
    channel.pending_participants = channel.pending_participants.filter(entry =>
      !aliases.includes(identity(pendingName(entry))));

    if (!peer.onboarding || typeof peer.onboarding !== 'object' || Array.isArray(peer.onboarding)) peer.onboarding = {};
    if (!peer.onboarding.channels || typeof peer.onboarding.channels !== 'object' || Array.isArray(peer.onboarding.channels)) {
      peer.onboarding.channels = {};
    }
    const prior = peer.onboarding.channels[channel.id] && typeof peer.onboarding.channels[channel.id] === 'object'
      ? peer.onboarding.channels[channel.id]
      : {};
    peer.onboarding.channels[channel.id] = {
      ...prior,
      first_ack: {
        state: 'verified',
        request_id: promotion.request_id,
        ts: promotion.ack.ts,
        store_path: promotion.store_path,
        line: promotion.ack.line,
      },
      channel_round_trip: prior.channel_round_trip ?? { state: 'pending' },
      reader_cadence: prior.reader_cadence ?? { state: 'pending' },
    };
  }
  return updated;
}

export async function runOnce({ readRegistry, readChannel, writeRegistry, apply = false, nowMs = Date.now() }) {
  if (typeof readRegistry !== 'function' || typeof readChannel !== 'function') fail('Registry and channel readers are required');
  const readSnapshot = async () => {
    const registryDoc = await readRegistry();
    if (!registryDoc || !registryDoc.registry || typeof registryDoc.sha !== 'string' || typeof registryDoc.head_sha !== 'string') {
      fail('Registry reader must return registry, blob SHA, and immutable master head SHA');
    }
    const channels = eligibleChannels(registryDoc.registry);
    const entries = await Promise.all(channels.map(async channel => [channel.id, await readChannel(channel, registryDoc.head_sha)]));
    const stores = Object.fromEntries(entries);
    return { registryDoc, report: planPromotions(registryDoc.registry, stores, nowMs) };
  };

  let current = await readSnapshot();
  if (!apply || current.report.promotions.length === 0) {
    return { ...current.report, applied: [], dry_run: !apply, registry_sha: current.registryDoc.sha };
  }
  if (typeof writeRegistry !== 'function') fail('A Registry writer is required when apply=true');

  current = await readSnapshot();
  if (current.report.promotions.length === 0) {
    return { ...current.report, applied: [], dry_run: false, registry_sha: current.registryDoc.sha };
  }
  const updatedRegistry = applyPromotionPlans(current.registryDoc.registry, current.report.promotions);
  await writeRegistry({
    registry: updatedRegistry,
    sha: current.registryDoc.sha,
    head_sha: current.registryDoc.head_sha,
    promotions: current.report.promotions,
  });
  return {
    ...current.report,
    applied: current.report.promotions.map(item => `${item.peer}@${item.channel}`),
    dry_run: false,
    registry_sha: current.registryDoc.sha,
    registry_head_sha: current.registryDoc.head_sha,
  };
}

function encodePath(path) {
  return path.split('/').map(segment => encodeURIComponent(segment)).join('/');
}

async function githubRequest(url, token, options = {}, fetchImpl = fetch) {
  if (!token) fail('Required GitHub token is unavailable');
  const response = await fetchImpl(url, {
    ...options,
    headers: {
      Accept: 'application/vnd.github+json',
      Authorization: `Bearer ${token}`,
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'flywheel-registry-first-ack-promoter',
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    let apiMessage = '';
    try {
      const body = await response.json();
      if (typeof body?.message === 'string') {
        apiMessage = body.message.replace(/[\r\n\t]+/g, ' ').slice(0, 240);
      }
    } catch {
      // The HTTP status and endpoint remain useful when a proxy returns non-JSON.
    }
    const method = String(options.method || 'GET').toUpperCase();
    let path = '[invalid URL]';
    try {
      path = new URL(url).pathname;
    } catch {
      // Do not include the raw URL: it may carry sensitive query parameters.
    }
    const detail = apiMessage ? `: ${apiMessage}` : '';
    fail(`GitHub API request failed: ${method} ${path} HTTP ${response.status}${detail}`);
  }
  return response;
}

async function getFile(repo, path, ref, token) {
  const base = process.env.GITHUB_API_URL || 'https://api.github.com';
  const url = `${base}/repos/${repo}/contents/${encodePath(path)}?ref=${encodeURIComponent(ref)}`;
  const response = await githubRequest(url, token);
  const data = await response.json();
  if (data.type !== 'file' || typeof data.content !== 'string' || typeof data.sha !== 'string') {
    fail(`GitHub API returned an invalid file object for ${repo}:${path}`);
  }
  return { sha: data.sha, text: Buffer.from(data.content.replace(/\s/g, ''), 'base64').toString('utf8') };
}

export async function writeRegistryCompareAndSwap({
  token,
  headSha,
  registry,
  promotions,
  fetchImpl = fetch,
  apiBase = process.env.GITHUB_API_URL || 'https://api.github.com',
}) {
  if (!headSha) fail('A master head SHA is required for the Registry compare-and-swap write');
  const base = apiBase.replace(/\/$/, '');
  const commitResponse = await githubRequest(`${base}/repos/${TARGET_REPO}/git/commits/${encodeURIComponent(headSha)}`, token, {}, fetchImpl);
  const headCommit = await commitResponse.json();
  if (headCommit.sha !== headSha || typeof headCommit.tree?.sha !== 'string') fail('GitHub API returned an invalid snapshot commit');

  const content = `${JSON.stringify(registry, null, 2)}\n`;
  const blobResponse = await githubRequest(`${base}/repos/${TARGET_REPO}/git/blobs`, token, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, encoding: 'utf-8' }),
  }, fetchImpl);
  const blob = await blobResponse.json();
  if (typeof blob.sha !== 'string') fail('GitHub API did not return a Registry blob SHA');

  const treeResponse = await githubRequest(`${base}/repos/${TARGET_REPO}/git/trees`, token, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      base_tree: headCommit.tree.sha,
      tree: [{ path: REGISTRY_PATH, mode: '100644', type: 'blob', sha: blob.sha }],
    }),
  }, fetchImpl);
  const tree = await treeResponse.json();
  if (typeof tree.sha !== 'string') fail('GitHub API did not return the updated Registry tree SHA');

  const roster = promotions.map(item => `${item.peer}@${item.channel}`).join(', ');
  const nextCommitResponse = await githubRequest(`${base}/repos/${TARGET_REPO}/git/commits`, token, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message: [
        '⌖scope=FWA-001',
        '▶action=register verified first ACKs',
        '⊗constraint=preserve round-trip ∧ reader cadence ∧ channel status',
        `⤵peers=${roster}`,
        '~state=Registry updated',
        'Implements: FWA-001',
        '[skip render]',
      ].join('\n'),
      tree: tree.sha,
      parents: [headSha],
    }),
  }, fetchImpl);
  const nextCommit = await nextCommitResponse.json();
  if (typeof nextCommit.sha !== 'string') fail('GitHub API did not return the Registry commit SHA');

  const currentRefResponse = await githubRequest(`${base}/repos/${TARGET_REPO}/git/ref/heads/${encodeURIComponent(REGISTRY_REF)}`, token, {}, fetchImpl);
  const currentRef = await currentRefResponse.json();
  if (currentRef?.object?.sha !== headSha) fail('Master head moved before compare-and-swap; Registry write aborted');

  await githubRequest(`${base}/repos/${TARGET_REPO}/git/refs/heads/${encodeURIComponent(REGISTRY_REF)}`, token, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sha: nextCommit.sha, force: false }),
  }, fetchImpl);
  return { commit_sha: nextCommit.sha };
}

async function main() {
  const apply = process.env.APPLY_PROMOTIONS === 'true';
  const repository = process.env.GITHUB_REPOSITORY || TARGET_REPO;
  if (repository !== TARGET_REPO) fail(`Refusing to run against unexpected repository ${repository}`);
  if (apply && process.env.GITHUB_REF !== 'refs/heads/master') fail('Refusing Registry writes outside refs/heads/master');

  const token = process.env.GITHUB_TOKEN;
  const readRegistry = async () => {
    const base = process.env.GITHUB_API_URL || 'https://api.github.com';
    const headResponse = await githubRequest(`${base}/repos/${TARGET_REPO}/git/ref/heads/${encodeURIComponent(REGISTRY_REF)}`, token);
    const headRef = await headResponse.json();
    const headSha = headRef?.object?.sha;
    if (typeof headSha !== 'string') fail('GitHub API did not return the master head SHA');
    const doc = await getFile(TARGET_REPO, REGISTRY_PATH, headSha, token);
    let registry;
    try {
      registry = JSON.parse(doc.text);
    } catch {
      fail('Registry JSON is malformed');
    }
    return { registry, sha: doc.sha, head_sha: headSha };
  };
  const readChannel = async (channel, headSha) => {
    const path = channelStorePath(channel);
    if (!path) fail(`Eligible channel ${channel.id} has an unsafe or missing JSONL path`);
    if (typeof headSha !== 'string') fail(`Immutable master head is unavailable for ${channel.id}`);
    const doc = await getFile(TARGET_REPO, path, headSha, token);
    return parseJsonl(doc.text);
  };
  const writeRegistry = async ({ registry, head_sha, promotions }) => {
    await writeRegistryCompareAndSwap({
      token,
      headSha: head_sha,
      registry,
      promotions,
    });
  };

  const result = await runOnce({ readRegistry, readChannel, writeRegistry, apply });
  const reportCell = value => String(value ?? '—').replace(/[\r\n]/g, ' ').replace(/::/g, ': :').replace(/\|/g, '\\|');
  const summary = [
    '## Flywheel first-ACK shared Registry watcher',
    `Mode: ${result.dry_run ? 'dry run' : 'apply-enabled'}`,
    `Eligible in-repository channels checked: ${result.channels_checked}`,
    `Pending channel enrollments checked in one shared pass: ${result.pending_count}`,
    `Pending entries on unsupported or unadmitted channels: ${result.excluded_pending_count}`,
    ...result.setup_warnings.map(warning => `Setup warning: ${reportCell(warning)}`),
    `Qualifying first-ACK promotions: ${result.promotions.length}`,
    `Registry updates applied: ${result.applied.length}`,
    '',
    '| Peer | Channel | State | Request (UTC) | ACK (UTC) |',
    '|---|---|---|---|---|',
    ...result.diagnostics.map(item => `| ${reportCell(item.peer)} | ${reportCell(item.channel)} | ${reportCell(item.state)} | ${reportCell(item.request_ts)} | ${reportCell(item.ack?.ts)} |`),
    '',
    `Collision/identity holds: ${result.blocked.length}`,
  ].join('\n');
  console.log(summary);
  if (process.env.GITHUB_STEP_SUMMARY) await appendFile(process.env.GITHUB_STEP_SUMMARY, `${summary}\n`);
}

const isMain = process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url;
if (isMain) {
  main().catch(error => {
    console.error(`flywheel-first-ack-promoter: ${error.message}`);
    process.exitCode = 1;
  });
}
