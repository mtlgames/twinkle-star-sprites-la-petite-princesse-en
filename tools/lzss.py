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
