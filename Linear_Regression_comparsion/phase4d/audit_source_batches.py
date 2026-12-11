"""Read-only Severson source audit. Run with Python 3.11+, NumPy and h5py."""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import h5py
import numpy as np


HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'phase4c1b' / 'original_data'
ATTIA_IDS = HERE.parent / 'phase4c' / 'mat_identity_metadata.csv'
MIRROR = 'https://huggingface.co/datasets/bsebench-org/severson-2019-raw/resolve/main/'
MATR = 'https://data.matr.io/1/projects/5c48dd2bc625d700019f3204'
FILES = {
    1: ('2017-05-12', 3025320241, '9d928ab978f0e3c70b31cb833a749fedd35094d01af76475d69b40aa3497f5ba'),
    2: ('2017-06-30', 2007331155, '63ab200d09ecb237fee5ef3a5c5db76e3212e3206a0bd92f769e1427fed338b8'),
    3: ('2018-04-12', 3236690412, '62c30e413b63e6144720e016deed3661fac8468641794a5807b123fe84717998'),
}
# MATLAB positions in LoadData.m translated to zero-based MAT rows.
AUTHOR_PAIRS = (7, 8, 9, 15, 16)
AUTHOR_TAIL_LENGTHS = (662, 981, 1060, 208, 482)
OPTIONAL_B1 = (8, 10, 12, 13, 22)
THRESHOLD = 0.88
EARLY = np.arange(10, 101)


def read_csv(path):
    with path.open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)


def verify(path, expected_size, expected_hash):
    size = path.stat().st_size
    if size != expected_size:
        raise ValueError(f'{path}: got {size}, expected {expected_size} bytes')
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != expected_hash:
        raise ValueError(f'{path}: SHA-256 mismatch ({digest})')
    print(f'verified {path.name}: {size} bytes, SHA-256 {digest}', flush=True)
    return dict(filename=path.name, local_path=str(path), url=MIRROR + path.name,
                size_bytes=size, sha256=digest, mirror_lfs_sha256=expected_hash,
                source_class='public Hugging Face mirror of official MATR release',
                official_project=MATR, status='size and SHA-256 match mirror LFS metadata')


def decode_mcos_string(file, mcos_refs, ref):
    """Decode the scalar MATLAB string encoding used in these three MAT files."""
    header = file[ref][:].ravel()
    if header.size != 6 or list(header[:4]) != [3707764736, 2, 1, 1]:
        raise ValueError(f'Unexpected scalar MATLAB string reference: {header}')
    packed = file[mcos_refs[int(header[4]) + 1]][:].ravel()
    if packed.dtype.kind != 'u' or packed.dtype.itemsize != 8 or list(packed[:4]) != [1, 2, 1, 1]:
        raise ValueError(f'Unexpected scalar MATLAB string payload: {packed[:5]}')
    size = int(packed[4])
    byte_data = packed[5:].astype('<u8').tobytes()
    if size * 2 > len(byte_data) or any(byte_data[size * 2:]):
        raise ValueError('Invalid scalar MATLAB string length or padding')
    return byte_data[:size * 2].decode('utf-16-le')


def batch3_diagnostics(file, summary, cycles, labels, q):
    diagnostics = {}
    for field in ('Tavg', 'Tmax'):
        temperatures = summary[field][:].ravel()
        valid = (labels > 1) & np.isfinite(temperatures)
        jumps = abs(np.diff(temperatures)[valid[1:] & valid[:-1]])
        diagnostics[f'{field}_median_abs_adjacent_jump_c'] = float(np.median(jumps)) if jumps.size else None
    valid_q = np.isfinite(q) & (q > 0)
    positions = np.flatnonzero(valid_q[1:] & valid_q[:-1] & (abs(np.diff(q)) > 0.02)) + 1
    diagnostics['qd_jump_over_0_02_target_labels'] = '|'.join(str(int(labels[p])) for p in positions)
    cycle10 = np.flatnonzero(labels == 10)
    if cycle10.size == 1:
        index = cycle10[0]
        current, voltage = (file[cycles[key][:].ravel()[index]][:].ravel() for key in ('I', 'V'))
        discharge = (current[:-1] < -1) & (current[1:] < -1)
        diagnostics['cycle10_discharge_voltage_increases_gt_1mv'] = int((np.diff(voltage)[discharge] > 0.001).sum())
    return diagnostics


def read_batch(number, path):
    with path.open('rb') as buffer, h5py.File(buffer, 'r') as file:
        batch = file['batch']
        refs = {key: batch[key][:].ravel() for key in ('summary', 'cycle_life', 'cycles', 'policy')}
        identity_fields = ('barcode', 'channel_id', 'policy_readable')
        identities = {key: batch[key][:].ravel() for key in identity_fields}
        mcos_refs = file['#subsystem#/MCOS'][:].ravel()
        records = []
        for i in range(len(refs['summary'])):
            barcode, channel = (
                decode_mcos_string(file, mcos_refs, identities[key][i]).strip()
                for key in ('barcode', 'channel_id')
            )
            policy = ''.join(map(chr, file[identities['policy_readable'][i]][:].ravel())).strip()
            summary = file[refs['summary'][i]]
            labels = summary['cycle'][:].ravel()
            q = summary['QDischarge'][:].ravel()
            assert labels.size == q.size and labels.size and np.all(labels == labels.astype(int))
            cycles = file[refs['cycles'][i]]
            discharge = cycles['Qd']
            discharge_refs = discharge[:].ravel()
            first_trace = file[discharge_refs[0]][:].ravel() if len(discharge_refs) and discharge_refs[0] else np.array([])
            early_positions = np.flatnonzero(np.isin(labels, EARLY))
            early_trace_refs_complete = (
                len(early_positions) == len(EARLY)
                and set(labels[early_positions]) == set(EARLY)
                and all(
                    all(bool(ref) for ref in cycles[field][:].ravel()[early_positions])
                    for field in ('V', 'I', 't', 'Qd')
                    if cycles[field].size == labels.size
                )
                and all(cycles[field].size == labels.size for field in ('V', 'I', 't', 'Qd'))
            )
            policy_raw = ''.join(map(chr, file[refs['policy'][i]][:].ravel()))
            trace_lengths = {k: int(v.size) for k, v in cycles.items()}
            boundary_current = None
            if (number == 1 and i < len(AUTHOR_PAIRS)) or (number == 2 and i in AUTHOR_PAIRS):
                current_refs = cycles['I'][:].ravel()
                current = file[current_refs[-1 if number == 1 else 0]][:].ravel()
                charge = current[np.isfinite(current) & (current > 0.5)]
                boundary_current = float(np.median(charge)) if charge.size else None
            diagnostics = batch3_diagnostics(file, summary, cycles, labels, q) if number == 3 else {}
            records.append(dict(batch=number, mat_row=i, matlab_index=i+1, barcode=barcode,
                                channel=channel, policy=policy,
                                policy_raw=policy_raw, author_cycle_life=float(file[refs['cycle_life'][i]][0, 0]),
                                labels=labels.astype(int), q=q, trace_length=discharge.size,
                                early_trace_refs_complete=early_trace_refs_complete,
                                continuation_boundary_charge_current_median_a=boundary_current,
                                trace_field_lengths_match=all(n == labels.size for n in trace_lengths.values()),
                                first_trace_all_zero=bool(first_trace.size and np.isfinite(first_trace).all()
                                                          and (first_trace == 0).all()), **diagnostics))
    print(f'Batch {number}: {len(records)} MAT rows', flush=True)
    return records


def metrics(labels, q):
    valid = np.isfinite(q) & (q > 0)
    above = np.flatnonzero(valid & (q >= THRESHOLD))
    below = np.flatnonzero(valid & (q < THRESHOLD))
    cross = below[below > above[0]] if above.size else np.array([], dtype=int)
    crossing = int(labels[cross[0]]) if cross.size else None
    early_counts = Counter(labels[valid])
    early = all(early_counts[n] == 1 for n in EARLY)
    adjacent = valid[:-1] & valid[1:]
    jumps = abs(np.diff(q)[adjacent])
    return dict(summary_length=len(q), first_cycle=int(labels[0]), last_cycle=int(labels[-1]),
                cycle_labels_contiguous=bool((np.diff(labels) == 1).all()),
                duplicate_cycle_labels=len(labels) - len(set(labels)),
                valid_initial_baseline=bool(above.size),
                first_baseline_cycle=int(labels[above[0]]) if above.size else None,
                last_qd_ah=float(q[-1]), min_valid_qd_ah=float(q[valid].min()) if valid.any() else None,
                valid_below_threshold_count=len(below), first_valid_below_cycle=int(labels[below[0]]) if below.size else None,
                observed_crossing=crossing is not None, first_crossing_cycle=crossing,
                early_window_10_100_complete=early, early_and_observed_endpoint=early and crossing is not None,
                early_window_before_crossing=early and crossing is not None and crossing > EARLY[-1],
                recovery_to_threshold_count=int((valid[cross[0]+1:] & (q[cross[0]+1:] >= THRESHOLD)).sum()) if cross.size else 0,
                invalid_qd_count=int((~valid).sum()),
                nonfinite_qd_count=int((~np.isfinite(q)).sum()),
                median_abs_adjacent_qd_jump_ah=float(np.median(jumps)) if jumps.size else None,
                max_abs_adjacent_qd_jump_ah=float(max(jumps)) if jumps.size else None,
                adjacent_qd_jumps_over_0_02_ah=int((jumps > 0.02).sum()))


def continuations(batches):
    pairs = {}
    rows = []
    b2_by_barcode = defaultdict(list)
    for tail in batches[2]:
        b2_by_barcode[tail['barcode'].upper()].append(tail)
    for i, (expected, expected_len) in enumerate(zip(AUTHOR_PAIRS, AUTHOR_TAIL_LENGTHS)):
        head = batches[1][i]
        candidates = b2_by_barcode[head['barcode'].upper()]
        assert len(candidates) == 1, (head['barcode'], 'ambiguous continuation')
        tail = candidates[0]
        assert tail['mat_row'] == expected and len(tail['q']) == expected_len
        h, t = head['labels'], tail['labels']
        assert (np.diff(h) == 1).all() and (np.diff(t) == 1).all()
        if t[0] == h[-1] + 1:
            offset = 0
        elif t[0] in (0, 1):
            offset = int(h[-1] + 1 - t[0])
        else:
            raise ValueError(f"{head['barcode']}: unexpected continuation start {t[0]}")
        labels = np.concatenate((h, t + offset))
        q = np.concatenate((head['q'], tail['q']))
        assert (np.diff(labels) == 1).all()
        pairs[i] = (tail, labels, q)
        valid_tail = np.flatnonzero(np.isfinite(tail['q']) & (tail['q'] > 0))
        rows.append(dict(barcode=head['barcode'].upper(), relation='verified_continuation',
                         batch1_mat_row=i, batch2_mat_row=tail['mat_row'],
                         batch1_channel=head['channel'], batch2_channel=tail['channel'],
                         channel_matches=head['channel'] == tail['channel'],
                         policy_matches=head['policy'] == tail['policy'], policy_raw_matches=head['policy_raw'] == tail['policy_raw'],
                         batch1_policy=head['policy'], batch2_policy=tail['policy'],
                         batch1_policy_raw=head['policy_raw'], batch2_policy_raw=tail['policy_raw'],
                         readable_policy_suffix_matches=head['policy'].endswith(tail['policy']),
                         raw_policy_suffix_matches=head['policy_raw'].endswith(tail['policy_raw']),
                         batch1_boundary_charge_median_a=head['continuation_boundary_charge_current_median_a'],
                         batch2_boundary_charge_median_a=tail['continuation_boundary_charge_current_median_a'],
                         batch1_last_label=int(h[-1]), batch2_first_raw_label=int(t[0]),
                         batch2_last_raw_label=int(t[-1]), batch2_summary_length=len(t),
                         batch2_offset=offset, batch2_first_joined_label=int(t[0] + offset),
                         batch2_first_valid_joined_label=int(t[valid_tail[0]] + offset) if valid_tail.size else None,
                         raw_label_overlap_count=len(set(h) & set(t)), joined_label_overlap_count=0,
                         summary_qd_exact_suffix_prefix_count=max(
                             (n for n in range(1, min(h.size, t.size) + 1)
                              if np.array_equal(head['q'][-n:], tail['q'][:n])), default=0),
                         batch1_last_qd_ah=float(head['q'][-1]), batch2_first_qd_ah=float(tail['q'][0]),
                         batch2_first_valid_qd_ah=float(tail['q'][valid_tail[0]]) if valid_tail.size else None,
                         early_window_in_batch1=metrics(h, head['q'])['early_window_10_100_complete'],
                         batch2_label_1_structural_zero_qd=structural_zero(tail)))
    return pairs, rows


def structural_zero(record):
    return bool(record['labels'][0] == 1 and record['q'][0] == 0 and record['first_trace_all_zero'])


def identity_crosswalk(batches, external, joins):
    occurrences = defaultdict(list)
    for batch, records in batches.items():
        for record in records:
            occurrences[record['barcode'].upper()].append((batch, record))
    for record in external:
        occurrences[record['barcode'].strip().upper()].append(('Attia', record))
    rows = []
    join_by_barcode = {r['barcode']: r for r in joins}
    for barcode, items in sorted(occurrences.items()):
        assert barcode and barcode != '<MISSING>'
        counts = Counter(b for b, _ in items)
        overlap = 'Attia' in counts and len(counts) > 1
        within = any(n > 1 for n in counts.values())
        cross = sum(b in counts for b in (1, 2, 3)) > 1
        relation = ('attia_overlap' if overlap else 'within_batch_duplicate' if within else
                    'verified_continuation' if cross and barcode in join_by_barcode else
                    'other_source_overlap' if cross else 'unique')
        row = dict(barcode=barcode, relation=relation, within_batch_duplicate=within,
                   source_cross_batch_overlap=cross, attia_source_overlap=overlap)
        for batch in (1, 2, 3, 'Attia'):
            group = [r for b, r in items if b == batch]
            prefix = f'batch{batch}' if isinstance(batch, int) else 'attia'
            row.update({f'{prefix}_count': len(group),
                        f'{prefix}_original_barcodes': '|'.join(r['barcode'] for r in group),
                        f'{prefix}_mat_rows': '|'.join(str(r['mat_row']) for r in group),
                        f'{prefix}_channels': '|'.join(r['channel'] for r in group),
                        f'{prefix}_policies': '|'.join(r['policy'] for r in group)})
        row.update(join_by_barcode.get(barcode, {}))
        rows.append(row)
    return rows


def batch3_flags(records):
    flags = defaultdict(list)
    channel46 = [r for r in records if r['channel'] == '46']
    assert len(channel46) == 1
    assert channel46[0]['matlab_index'] == 38
    flags[channel46[0]['mat_row']].append('channel_46_collection_problem')
    retained = []
    for r in records:
        if r is channel46[0]:
            continue
        if r['q'][-1] > 0.885:
            flags[r['mat_row']].append('last_qd_gt_0_885')
        else:
            retained.append(r)
    for index in (3, 40, 41):
        flags[retained[index-1]['mat_row']].append(f'author_noisy_post_filter_index_{index}')
    return flags


def audit_rows(batches, pairs, flags):
    continuation_rows = {tail['mat_row'] for tail, _, _ in pairs.values()}
    rows = []
    for batch, records in batches.items():
        for r in records:
            i = r['mat_row']
            raw = metrics(r['labels'], r['q'])
            eligible = batch != 2 or i not in continuation_rows
            row = {k: v for k, v in r.items() if k not in ('labels', 'q')}
            row.update(raw, label_1_structural_zero_qd=structural_zero(r), included_as_physical_cell=eligible,
                       raw_endpoint_minus_author=(raw['first_crossing_cycle'] - r['author_cycle_life']
                                                  if raw['observed_crossing'] else None),
                       author_load_data_flag='|'.join(flags[i]) if batch == 3 else '',
                       batch1_optional_author_exclusion=batch == 1 and i in OPTIONAL_B1)
            if eligible:
                author_adjusted = r['author_cycle_life']
                effective = raw
                if batch == 1 and i in pairs:
                    tail, labels, q = pairs[i]
                    effective = metrics(labels, q)
                    row['continuation_batch2_mat_row'] = tail['mat_row']
                    row['continuation_author_cycle_life'] = tail['author_cycle_life']
                    author_adjusted += len(tail['q'])
                    row['continuation_author_life_plus_offset'] = tail['author_cycle_life'] + int(labels[len(r['q'])] - tail['labels'][0])
                row.update({f'effective_{k}': v for k, v in effective.items()})
                row['effective_author_comparator'] = author_adjusted
                row['effective_early_trace_refs_complete'] = (
                    r['early_trace_refs_complete'] if batch != 1 or i not in pairs
                    or raw['last_cycle'] >= EARLY[-1] else None
                )
                if effective['observed_crossing']:
                    row['effective_endpoint_minus_raw_author'] = effective['first_crossing_cycle'] - r['author_cycle_life']
                    row['effective_endpoint_minus_author_comparator'] = effective['first_crossing_cycle'] - author_adjusted
            rows.append(row)
    return rows


def main():
    batches = {}
    manifest = []
    for batch, (date, size, digest) in FILES.items():
        path = DATA / f'{date}_batchdata_updated_struct_errorcorrect.mat'
        verification = verify(path, size, digest)
        if batch in (2, 3):
            manifest.append(verification)
        batches[batch] = read_batch(batch, path)
    prior_matlab = read_csv(DATA.parent / 'original_mat_identity.csv')
    observed = [{k: str(r[k]) for k in ('mat_row', 'channel', 'barcode', 'policy')} for r in batches[1]]
    assert observed == prior_matlab, 'MATLAB identity export and HDF5 decoding disagree for Batch 1'
    print(f'Batch 1 identity matches MATLAB export ({len(observed)} rows)', flush=True)
    external = read_csv(ATTIA_IDS)
    assert len(external) == 45
    pairs, joins = continuations(batches)
    crosswalk = identity_crosswalk(batches, external, joins)
    flags = batch3_flags(batches[3])
    rows = audit_rows(batches, pairs, flags)
    write_csv('source_batch23_download_manifest.csv', manifest)
    write_csv('source_batches_123_audit.csv', rows)
    write_csv('source_batches_123_identity_crosswalk.csv', crosswalk)
    for batch in batches:
        raw = [r for r in rows if r['batch'] == batch]
        group = [r for r in raw if r['included_as_physical_cell']]
        print(f'Batch {batch}: raw={len(raw)} raw crossings={sum(r["observed_crossing"] for r in raw)} '
              f'physical={len(group)} ' + ' '.join(f'{key}={sum(r["effective_" + key] for r in group)}'
                  for key in ('valid_initial_baseline', 'observed_crossing',
                              'early_window_10_100_complete', 'early_and_observed_endpoint')))
    print('Identity:', dict(Counter(r['relation'] for r in crosswalk)))
    print('Batch 3 flagged rows:', {i: f for i, f in sorted(flags.items()) if f})
    for join in joins:
        print('Continuation:', join)


if __name__ == '__main__':
    main()
