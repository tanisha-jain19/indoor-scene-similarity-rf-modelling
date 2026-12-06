"""Audit final artifacts independently of the pipeline completion message."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')


def read(relative):
    return json.loads((ROOT / relative).read_text())


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def main():
    manifest = read('metadata/manifest.json')
    split = read('metadata/split.json')
    summary = read('reports/full_results.json')
    assert len(manifest['files']) == 21
    assert summary['state'] == 'complete'
    assert summary['recordings_audited'] == 21
    assert summary['raw_records_audited'] == split['records_audited'] == 426864
    assert sha(ROOT / 'metadata/index.npz') == split['index_sha256']
    raw_total = valid_total = 0
    for entry in manifest['files']:
        name = entry['recording']
        report = read(f'reports/{name}_preprocessing.json')
        path = ROOT / 'processed' / f'{name}.npz'
        assert report['records_total'] == entry['records']
        assert report['raw_checksum'] == entry['checksum']
        assert report['calibration_sha256'] == entry['calibration_sha256']
        assert report['records_valid'] + len(report['invalid_record_ids']) == entry['records']
        assert path.stat().st_size == report['artifact_bytes']
        assert sha(path) == report['artifact_sha256'], name
        raw_total += report['records_total']
        valid_total += report['records_valid']
    assert raw_total == 426864 and valid_total == split['records_finite']
    print('PASS: all 21 processed artifact hashes and 426864 raw-record audits', flush=True)
    assert len(split['conditions']) == 5
    assert summary['conditions'] == split['conditions']
    with np.load(ROOT / 'metadata/index.npz') as index:
        assert len(index['positions']) == valid_total
        for ci, condition in enumerate(split['conditions']):
            folder = f'checkpoints/{condition}'
            progress = read(f'{folder}/progress.json')
            metrics = read(f'{folder}/metrics.json')
            inference = read(f'{folder}/inference_check.json')
            counts = split['split_counts'][condition]
            assert progress['state'] == 'complete' and progress['evaluation_complete']
            assert progress['steps'] == progress['total_steps'] == counts['train'] * 2
            assert metrics['config']['index_sha256'] == split['index_sha256']
            assert metrics == summary['per_condition'][condition]
            assert inference == summary['inference_checks'][condition]
            assert inference['status'] == 'pass'
            assert inference['stored_prediction_max_abs'] < inference['tolerance']
            for label, code in [('validation', 1), ('test', 2)]:
                expected = np.flatnonzero((index['condition'] == ci) & (index['split'] == code))
                assert len(expected) == counts[label]
                for values in metrics['metrics'][label].values():
                    assert values['records'] == len(expected)
                    assert all(math.isfinite(v) for v in values.values())
                with np.load(ROOT / folder / f'{label}_predictions.npz') as predictions:
                    assert np.array_equal(predictions['global_id'], expected)
                    for model in ('conditional_gaussians', 'position_mlp'):
                        values = predictions[model]
                        assert values.shape == (len(expected), 2, 32, 64)
                        assert np.isfinite(values).all()
            print('PASS:', condition, 'training, evaluation coverage and independent inference', flush=True)
    for model, aggregate in summary['aggregate_test'].items():
        parts = [v['metrics']['test'][model] for v in summary['per_condition'].values()]
        count = sum(v['records'] for v in parts)
        mse = sum(v['records'] * v['mse_normalized_db'] for v in parts) / count
        assert aggregate['test_records'] == count
        assert math.isclose(aggregate['mse_normalized_db'], mse, abs_tol=1e-12)
    report_text = (ROOT / 'FULL_RUN_REPORT.md').read_text()
    assert '426,864' in report_text and 'not unmodified paper reproduction' in report_text
    artifacts = read('reports/artifact_manifest.json')
    for relative, expected in artifacts.items():
        path = ROOT / relative
        assert path.stat().st_size == expected['bytes']
        assert sha(path) == expected['sha256'], relative
    print('PASS: FULL_RUN_REPORT.md, full_results.json and artifact manifest verified', flush=True)
    print(json.dumps(summary['aggregate_test'], indent=2))


if __name__ == '__main__':
    main()
