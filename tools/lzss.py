"""SLPS_255.34 bitwise LZSS. See docs/re/compression.md."""
import struct

QWORD = struct.Struct("<Q")
PARAMS = (0x040C, 0x040D, 0x050D)


def _widths(param):
    if param not in PARAMS:
        raise ValueError(f"unknown LZSS parameter {param:#x}")
    return param & 255, param >> 8


def decompress(payload, param, size, *, tail_distances=None):
    """Decode exactly size bytes, checking the same bounds as the game's loader."""
    dist_bits, len_bits = _widths(param)
    if len(payload) % 8:
        raise ValueError("partial LZSS qword")
    pos = word = left = 0

    def read(n):
        nonlocal pos, word, left
        high = 0
        if left < n:
            # Only a split field puts the high bits first.
            n -= left
            high = word << n
            if pos == len(payload):
                raise ValueError("truncated LZSS stream")
            word = QWORD.unpack_from(payload, pos)[0]
            pos += 8
            left = 64
        result = high | (word & ((1 << n) - 1))
        word >>= n
        left -= n
        return result

    out = bytearray()
    while len(out) < size:
        if read(1):
            out.append(read(8))
        else:
            distance = read(dist_bits) + 1
            length = read(len_bits) + 2
            if distance > len(out):
                raise ValueError("LZSS reference before start")
            if len(out) + length > size:
                raise ValueError("LZSS output overrun")
            if tail_distances is not None and size - len(out) < (1 << len_bits) + 1:
                tail_distances[len(out)] = distance
            # An overlapping copy repeats the bytes up to the current position.
            start = len(out) - distance
            piece = out[start:start + length]
            if length > distance:
                piece = (piece * ((length + distance - 1) // distance))[:length]
            out.extend(piece)
    if pos != len(payload):
        raise ValueError("unused LZSS qwords")
    return bytes(out)


def _matches(data, window, limit):
    """Yield greedy (position, length, distance) tokens in the retail tie order.

    One binary search tree per first byte. Insert every suffix, even inside
    a match. The first longest prefix encountered wins. Exact matches replace
    the older node. Keep window + 1 slots so distance == window is reachable.
    """
    size = len(data)
    data += bytes(limit)
    slots = window + 1
    # -1 is null (with a spare cell for writes to parent[-1]), -2 is retired.
    root = [-1] * 256
    parent = [-1] * (slots + 1)
    low = [-1] * slots
    high = [-1] * slots
    keys = [None] * slots
    next_token = 0
    for i in range(size):
        slot = i % slots
        if i >= slots and parent[slot] != -2:
            # Evict the expired suffix. Splice in its in-order predecessor
            # when both children exist. Using the successor changes later ties.
            p = parent[slot]
            left, right = low[slot], high[slot]
            if left == -1 or right == -1:
                child = left if right == -1 else right
            else:
                child = left
                if high[child] != -1:
                    while high[child] != -1:
                        child = high[child]
                    high[parent[child]] = low[child]
                    parent[low[child]] = parent[child]
                    low[child] = left
                    parent[left] = child
                high[child] = right
                parent[right] = child
            parent[child] = p
            if p == -1:
                root[data[i - slots]] = child
            elif low[p] == slot:
                low[p] = child
            else:
                high[p] = child

        key = keys[slot] = data[i:i + limit]
        node = root[key[0]]
        p = -1
        best = 1
        distance = 0
        while node != -1:
            other = keys[node]
            if key == other:
                best = limit
                distance = (slot - node) % slots
                break
            if i == next_token and key[1:best + 1] == other[1:best + 1]:
                best += 1
                while key[best] == other[best]:
                    best += 1
                distance = (slot - node) % slots
            p = node
            branch = low if key < other else high
            node = branch[p]

        if node != -1:
            parent[node] = -2
            parent[low[node]] = parent[high[node]] = slot
            low[slot], high[slot] = low[node], high[node]
        else:
            low[slot] = high[slot] = -1
        parent[slot] = p
        if p == -1:
            root[key[0]] = slot
        else:
            branch[p] = slot
        if i == next_token:
            length = min(best, size - i)
            yield i, length, distance
            next_token += length


def compress(data, param, *, tail_distances=None):
    """Compress independently, retaining optional end-of-file match tie choices.

    The retail encoder can break ties on lookahead beyond the end of a file.
    Only accept a hint in the last incomplete window, and only when it
    produces the same bytes for the full length chosen by the new encoder.
    """
    dist_bits, len_bits = _widths(param)
    out = bytearray()
    word = used = 0

    def write(value, n):
        nonlocal word, used
        if used + n >= 64:
            n -= 64 - used
            out.extend(QWORD.pack(word | ((value >> n) << used)))
            word = value & ((1 << n) - 1)
            used = n
        else:
            word |= value << used
            used += n

    for i, length, distance in _matches(bytes(data), 1 << dist_bits, (1 << len_bits) + 1):
        if length == 1:
            write(1, 1)
            write(data[i], 8)
        else:
            if tail_distances and len(data) - i < (1 << len_bits) + 1:
                d = tail_distances.get(i)
                if (d and 1 <= d <= min(i, 1 << dist_bits)
                        and data[i - d:i - d + length] == data[i:i + length]):
                    distance = d
            write(0, 1)
            write(distance - 1, dist_bits)
            write(length - 2, len_bits)
    if used:
        out.extend(QWORD.pack(word))
    return bytes(out)


def _tokenize(payload, param, size):
    """Decode an original LZSS stream into (out_pos, bit_start, kind, a, b) tokens."""
    dist_bits, len_bits = _widths(param)
    pos = word = left = bit_pos = 0

    def read(n):
        nonlocal pos, word, left, bit_pos
        bit_pos += n
        high = 0
        if left < n:
            n -= left
            high = word << n
            word = QWORD.unpack_from(payload, pos)[0]
            pos += 8
            left = 64
        result = high | (word & ((1 << n) - 1))
        word >>= n
        left -= n
        return result

    out_len, tokens = 0, []
    while out_len < size:
        b0 = bit_pos
        if read(1):
            tokens.append((out_len, b0, 1, read(8), 0))
            out_len += 1
        else:
            d, l = read(dist_bits) + 1, read(len_bits) + 2
            tokens.append((out_len, b0, 0, d, l))
            out_len += l
    return tokens


def _unchanged_spans(orig, new, min_len):
    """Find long identical byte runs (new_a, new_b, orig_a) between orig and new, including shifted slots."""
    block = 128
    idx = {}
    for o in range(0, len(orig) - block, block):
        chunk = orig[o:o + block]
        if len(set(chunk)) > 8 and chunk not in idx:
            idx[chunk] = o
    spans, i, n, shift = [], 0, len(new), len(orig) - len(new)
    while i < n - block:
        chunk = new[i:i + block]
        o = None
        if i + block <= len(orig) and chunk == orig[i:i + block] and len(set(chunk)) > 4:
            o = i
        elif 0 <= i + shift <= len(orig) - block and chunk == orig[i + shift:i + shift + block] and len(set(chunk)) > 4:
            o = i + shift
        elif i % block == 0:
            o = idx.get(chunk)
        if o is not None:
            a, oa, lo = i, o, spans[-1][1] if spans else 0
            while a > lo and oa > 0 and new[a - 1] == orig[oa - 1]:
                a -= 1
                oa -= 1
            b, ob = i + block, o + block
            while b < n and ob < len(orig) and new[b] == orig[ob]:
                b += 1
                ob += 1
            if b - a >= min_len:
                spans.append((a, b, oa))
                i = b
                continue
        i += block
    return spans


def compress_aligned(data, param, orig_data, orig_payload):
    """Compress `data`, aligning each unchanged suffix's 64-bit word phase to `orig_payload` so unchanged art stays
    byte-identical in the compressed stream (keeps binary patches free of bit-shifted original artwork)."""
    data, orig_data = bytes(data), bytes(orig_data)
    dist_bits, len_bits = _widths(param)
    window, limit, match_bits = 1 << dist_bits, (1 << len_bits) + 1, 1 + dist_bits + len_bits
    orig_tokens = _tokenize(orig_payload, param, len(orig_data))
    orig_idx = {t[0]: k for k, t in enumerate(orig_tokens)}
    syncs = []
    for na, nb, oa in _unchanged_spans(orig_data, data, window + 512):
        ob = oa + (nb - na)
        start_o = 0 if (na == 0 and oa == 0) else oa + window
        k0 = next((orig_idx[p] for p in range(start_o, ob - 64) if p in orig_idx), None)
        if k0 is None:
            continue
        k1 = k0
        while k1 < len(orig_tokens):
            op, _, kind, _, b = orig_tokens[k1]
            if op + (1 if kind else b) > ob:
                break
            k1 += 1
        if k1 - k0 < 64:
            continue
        sync_oa = orig_tokens[k0][0]
        last = orig_tokens[k1 - 1]
        sync_ob = last[0] + (1 if last[2] else last[4])
        sync_na, sync_nb = na + (sync_oa - oa), na + (sync_ob - oa)
        if syncs and sync_na < syncs[-1][1]:
            continue
        syncs.append((sync_na, sync_nb, k0, k1))

    raw_tokens = list(_matches(data, window, limit))
    out, word, used = bytearray(), 0, 0

    def write(value, n):
        nonlocal word, used
        if used + n >= 64:
            n -= 64 - used
            out.extend(QWORD.pack(word | ((value >> n) << used)))
            word = value & ((1 << n) - 1)
            used = n
        else:
            word |= value << used
            used += n

    def emit(i, length, distance):
        if length == 1:
            write(1, 1)
            write(data[i], 8)
        else:
            write(0, 1)
            write(distance - 1, dist_bits)
            write(length - 2, len_bits)

    ti, nt = 0, len(raw_tokens)
    for sna, snb, k0, k1 in syncs:
        seg = []
        while ti < nt and raw_tokens[ti][0] < sna:
            p, l, d = raw_tokens[ti]
            if p + l <= sna:
                seg.append((p, l, d))
                ti += 1
            else:
                rem = sna - p
                seg.append((p, 1, 0) if rem == 1 else (p, rem, d))
                ti += 1
                break
        while ti < nt and raw_tokens[ti][0] < snb:
            p, l, d = raw_tokens[ti]
            if p + l > snb:
                break
            ti += 1
        # Shortening a match of length L >= 3 by 1 byte + 1 literal adds +9 bits (9*57 == 1 mod 64).
        seg_bits = sum(9 if l == 1 else match_bits for _, l, _ in seg)
        need = (orig_tokens[k0][1] - (used + seg_bits)) % 64
        if need:
            rem_k, adjusted = (need * 57) % 64, []
            for p, l, d in reversed(seg):
                if rem_k > 0 and l >= 3:
                    take = min(rem_k, l - 2)
                    for j in range(take):
                        adjusted.append((p + l - 1 - j, 1, 0))
                    adjusted.append((p, l - take, d))
                    rem_k -= take
                else:
                    adjusted.append((p, l, d))
            if rem_k == 0:
                seg = list(reversed(adjusted))
        for p, l, d in seg:
            emit(p, l, d)
        for k in range(k0, k1):
            _, _, kind, a, b = orig_tokens[k]
            if kind:
                write(1, 1)
                write(a, 8)
            else:
                write(0, 1)
                write(a - 1, dist_bits)
                write(b - 2, len_bits)
        if ti < nt and raw_tokens[ti][0] < snb:
            p, l, d = raw_tokens[ti]
            for j in range(snb, p + l):
                emit(j, 1, 0)
            ti += 1
    while ti < nt:
        emit(*raw_tokens[ti])
        ti += 1
    if used:
        out.extend(QWORD.pack(word))
    return bytes(out)
