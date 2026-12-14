"""Offline checks of saved IOS/Packet Tracer text; never proof of execution."""
import re


def result(status, reason):
    return {'status': status, 'reason': reason}


def neighbors(text):
    return sorted(set(m.group(1) for line in text.splitlines()
        if (m := re.match(r'^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+FULL(?:/\S+)?\s+', line))))


def ping_counts(text, target):
    if not re.search(r'(?<![\d.])' + re.escape(target) + r'(?![\d.])', text):
        return None
    sent = re.search(r'(?:Sent|送信)\s*=\s*(\d+)', text, re.I)
    received = re.search(r'(?:Received|受信)\s*=\s*(\d+)', text, re.I)
    if sent and received:
        return int(sent[1]), int(received[1])
    # IOS router style is accepted when a single ping result is captured.
    rate = re.search(r'Success rate is\s+\d+\s+percent\s*\((\d+)\s*/\s*(\d+)\)', text, re.I)
    return (int(rate[2]), int(rate[1])) if rate else None


def validate_output(spec, text):
    """Return PASS, FAIL or REVIEW_REQUIRED for one saved command transcript.

    Use one measurement per file; concatenated attempts are ambiguous. A PASS
    concerns parsed assertions only, not provenance, skills or actual hardware.
    """
    if not isinstance(text, str) or len(text.strip()) < 20:
        return result('REVIEW_REQUIRED', '出力不足。コマンドと実測結果を保存してください。')
    text = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', text)
    name, stage = spec['id'], spec['stage']
    if 'neighbors-' in name:
        ids = {'R1': '1.1.1.1', 'R2': '2.2.2.2', 'R3': '3.3.3.3'}
        expected = sorted(v for k, v in ids.items() if k != spec['device'])
        if stage == 'fault':
            expected = ['1.1.1.1']
        if stage == 'failover':
            expected = ['3.3.3.3']
        recognizable = re.search(r'Neighbor ID|\d+\.\d+\.\d+\.\d+\s+\d+\s+(?:FULL|2WAY|INIT|EXSTART|EXCHANGE|LOADING|DOWN)', text, re.I)
        if not recognizable:
            return result('REVIEW_REQUIRED', 'OSPF隣接表の形式を認識できません。')
        # Repeated tables can hide a later loss of adjacency.
        if len(re.findall(r'(?im)^\s*Neighbor ID\b', text)) > 1:
            return result('REVIEW_REQUIRED', '隣接表は1回分だけ保存してください。')
        rows = re.findall(r'(?m)^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+(?:FULL|2WAY|INIT|EXSTART|EXCHANGE|LOADING|DOWN)\b', text)
        if len(rows) != len(set(rows)):
            return result('REVIEW_REQUIRED', '隣接IDが重複しています。単一測定を確認してください。')
        actual = neighbors(text)
        return result('PASS' if actual == expected else 'FAIL', f'FULL隣接: {actual}; 期待: {expected}')
    if 'ping-HQ-A' in name:
        # Reject concatenated attempts; otherwise a later failed attempt could
        # be hidden by an earlier successful summary.
        count = len(re.findall(r'(?:Sent|送信)\s*=|Success rate is', text, re.I))
        parsed = ping_counts(text, '192.168.20.10')
        if count != 1 or parsed is None:
            return result('REVIEW_REQUIRED', '192.168.20.10宛てのping結果を1回分だけ保存してください。')
        sent, received = parsed
        ok = sent >= 4 and sent == received
        return result('PASS' if ok else 'FAIL', f'送信{sent}・受信{received}。ARP解決後の全応答が必要。')
    if 'timers-' in name:
        matches = list(re.finditer(r'Timer intervals configured,\s*Hello\s+(\d+)\s*,\s*Dead\s+(\d+)', text, re.I))
        if len(matches) != 1:
            return result('REVIEW_REQUIRED', 'タイマー出力は1回分だけ保存してください。')
        m = matches[0]
        interface = re.search(r'(?:GigabitEthernet|Gi|G)0/2\b', text, re.I)
        address = '10.0.0.5/30' if spec['device'] == 'R2' else '10.0.0.6/30'
        if not m or not interface or address not in text:
            return result('REVIEW_REQUIRED', 'Gi0/2のIP・Hello・Deadを含む両端の出力を保存してください。')
        expected = 20 if spec['device'] == 'R2' else 10
        return result('PASS' if int(m[1]) == expected and int(m[2]) > int(m[1]) else 'FAIL',
                      f'Hello={m[1]}・Dead={m[2]} / 障害時の期待Hello={expected}')
    if 'route-R1' in name:
        lines = text.splitlines()
        routes = []
        for i, line in enumerate(lines):
            if re.match(r'^\s*O(?:\s+(?:IA|E1|E2|N1|N2))?\s+192\.168\.20\.0/24\b', line):
                block = [line]
                for continuation in lines[i+1:]:
                    if not re.match(r'^\s+(?:\[|via\b)', continuation):
                        break
                    block.append(continuation)
                routes.append('\n'.join(block))
        if len(routes) > 1:
            return result('REVIEW_REQUIRED', '対象経路の表が複数あります。単一測定を保存してください。')
        if not routes:
            if '192.168.20.0/24' in text or 'Gateway of last resort' in text:
                return result('FAIL', '対象LANのOSPF経路がありません。')
            return result('REVIEW_REQUIRED', 'show ip routeの対象OSPF経路を認識できません。')
        joined = '\n'.join(routes)
        hops = re.findall(r'\bvia\s+(\d+\.\d+\.\d+\.\d+)', joined)
        return result('PASS' if hops and set(hops) == {'10.0.0.10'} else 'FAIL', f'対象LANのnext-hop: {hops}; 期待: 10.0.0.10のみ')
    if 'trace-HQ-A' in name:
        # Read only numbered hop rows, excluding the command and destination
        # header. This catches a traceroute that stops before the destination.
        ips = []
        hop_numbers = []
        for line in text.splitlines():
            row = re.match(r'^\s*(\d+)\s+', line)
            if row:
                hop_numbers.append(int(row[1]))
                addresses = re.findall(r'\b\d+\.\d+\.\d+\.\d+\b', line)
                if len(set(addresses)) != 1:
                    return result('FAIL', '応答欠落または複数経路を含むhopがあります。')
                ips.append(addresses[0])
        if len(hop_numbers) != len(set(hop_numbers)):
            return result('REVIEW_REQUIRED', '複数のtracert測定が混在しています。')
        if not ips:
            return result('REVIEW_REQUIRED', 'PC-HQのtracert hop行を認識できません。')
        sequence = ['192.168.10.1', '10.0.0.10', '10.0.0.5', '192.168.20.10']
        ok = ips == sequence and hop_numbers == list(range(1, len(sequence)+1))
        return result('PASS' if ok else 'FAIL', f'HQ起点のhop: {ips}; 期待: {sequence}')
    if 'acl-B-HQ' in name:
        # A nonzero counter alone could be from an older ping. Require before
        # and after blocks and a denied ping between them.
        parts = re.split(r'(?im)^=== ACL (BEFORE|AFTER) ===\s*$', text)
        if len(parts) != 5 or parts[1] != 'BEFORE' or parts[3] != 'AFTER':
            return result('REVIEW_REQUIRED', '=== ACL BEFORE === と === ACL AFTER === でカウンタ前後を区切ってください。')
        if len(re.findall(r'(?:Sent|送信)\s*=|Success rate is', text, re.I)) != 1:
            return result('REVIEW_REQUIRED', 'ACL試験のpingは1回分を保存してください。')
        ping = ping_counts(parts[2], '192.168.10.10')
        def deny_counter(block):
            header = re.search(r'(?:Extended IP access list|ip access-list extended)\s+BRANCHB-IN\b', block, re.I)
            if not header:
                return None
            # Limit the match to the named ACL stanza.
            tail = re.split(r'(?:Extended IP access list|ip access-list extended)\s+\S+', block[header.end():], flags=re.I)[0]
            m = re.search(r'deny\s+ip\s+192\.168\.30\.0\s+0\.0\.0\.255\s+192\.168\.10\.0\s+0\.0\.0\.255\s*(?:\((\d+)\s+matches?\))?\s*$', tail, re.I | re.M)
            return int(m[1] or 0) if m else None
        before, after = deny_counter(parts[2]), deny_counter(parts[4])
        if ping is None or before is None or after is None:
            return result('REVIEW_REQUIRED', 'PC-B→HQのpingとBRANCHB-INの同一deny行の前後値が必要です。')
        ok = ping[0] >= 4 and ping[1] == 0 and after > before
        return result('PASS' if ok else 'FAIL', f'受信{ping[1]}/{ping[0]}・denyカウンタ{before}→{after}')
    return result('REVIEW_REQUIRED', 'この形式の自動比較は未対応です。')
