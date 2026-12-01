"""Validation of the KASBEX CAMRa/Kepler L1 files to be archived at CEDA (config.archive_paths: CAMRa v1.0.1 as made by
Chris Walden, Kepler v1.0.1 as corrected by kasbex_essd.kepler_fix), for all five IOPs.

* run_checksit: NCAS-Radar compliance of every L1 file (RHI, PPI, ...) with checksit, one CSV per case/radar.
* check_data_values: simple data-value checks that checksit does not do (bad pointing, fixed_angle vs measured
  angle, short scans, non-monotonic time, non-finite values, file name vs metadata), one CSV per case/radar.
* summarise_validation: combined CSVs plus a Markdown report with counts per case/radar and per error/issue type.

checksit is run from its JASMIN install (see kasbex_essd.validation), so this only runs on JASMIN.
"""
from pathlib import Path

import pandas as pd

from remake import Remake, rule
from kasbex_essd import config as conf
from kasbex_essd.validation import check_values, run_checksit

slurm_config = {'account': 'afesp', 'partition': 'standard', 'qos': 'standard', 'mem': 16000}
rmk = Remake(config=dict(slurm=slurm_config))

OUTDIR = conf.OUTDIR / 'validation'
RADARS = conf.RADARS


def l1_inputs(case, radar):
    # One key per file: remake input values must be single paths.
    return {f'file_{i}': path for i, path in enumerate(conf.archive_paths(case, radar))}


@rule(
    inputs=l1_inputs,
    outputs={'csv': str(OUTDIR / 'checksit' / 'checksit_{case}_{radar}.csv')},
    matrix={'case': conf.CASES, 'radar': RADARS},
    uses={'run_checksit': run_checksit},
)
def run_checksit_on_case(inputs, outputs, case, radar):
    df = pd.DataFrame(run_checksit(list(inputs.values())))
    Path(outputs['csv']).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(outputs['csv'], index=False)


@rule(
    inputs=l1_inputs,
    outputs={'csv': str(OUTDIR / 'data_values' / 'data_values_{case}_{radar}.csv')},
    matrix={'case': conf.CASES, 'radar': RADARS},
    uses={'check_values': check_values},
)
def check_data_values(inputs, outputs, case, radar):
    df = pd.DataFrame([check_values(path) for path in inputs.values()])
    Path(outputs['csv']).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(outputs['csv'], index=False)


def summary_inputs():
    inputs = {}
    for case in conf.CASES:
        for radar in RADARS:
            inputs[f'checksit_{case}_{radar}'] = str(run_checksit_on_case.outputs['csv']).format(case=case, radar=radar)
            inputs[f'values_{case}_{radar}'] = str(check_data_values.outputs['csv']).format(case=case, radar=radar)
    return inputs


def count_messages(series):
    """Count each ' || '-separated message across all rows."""
    msgs = series.fillna('').str.split(r' \|\| ').explode()
    return msgs[msgs != ''].value_counts()


def load_all(inputs, prefix):
    dfs = []
    for case in conf.CASES:
        for radar in RADARS:
            df = pd.read_csv(inputs[f'{prefix}_{case}_{radar}'])
            dfs.append(df.assign(case=case, radar=radar))
    return pd.concat(dfs, ignore_index=True)


@rule(
    inputs=summary_inputs(),
    outputs={
        'report': str(OUTDIR / 'validation_report.md'),
        'checksit': str(OUTDIR / 'checksit_all.csv'),
        'values': str(OUTDIR / 'data_values_all.csv'),
    },
    depends_on=[run_checksit_on_case, check_data_values],
    uses={'load_all': load_all, 'count_messages': count_messages, 'RADARS': RADARS},
)
def summarise_validation(inputs, outputs):
    chk = load_all(inputs, 'checksit')
    val = load_all(inputs, 'values')
    chk.to_csv(outputs['checksit'], index=False)
    val.to_csv(outputs['values'], index=False)

    lines = ['# KASBEX L1 validation report', '']
    lines += ['## checksit (NCAS-Radar compliance, errors only)', '',
              '| case | radar | files | compliant | failed | unknown |', '|---|---|---|---|---|---|']
    for (case, radar), g in chk.groupby(['case', 'radar']):
        n = g.status.value_counts()
        lines.append(f'| {case} | {radar} | {len(g)} | {n.get("compliant", 0)} | {n.get("failed", 0)} '
                     f'| {n.get("unknown", 0)} |')
    for radar in RADARS:
        counts = count_messages(chk[chk.radar == radar].errors)
        lines += ['', f'### {radar}: checksit errors (number of files)', '']
        lines += [f'- {n}: {msg}' for msg, n in counts.items()] or ['- none']

    lines += ['', '## Data-value checks', '',
              '| case | radar | files | files with issues |', '|---|---|---|---|']
    for (case, radar), g in val.groupby(['case', 'radar']):
        lines.append(f'| {case} | {radar} | {len(g)} | {int((g.issues.fillna("") != "").sum())} |')
    for radar in RADARS:
        counts = count_messages(val[val.radar == radar].issues)
        lines += ['', f'### {radar}: data-value issues (number of files)', '']
        lines += [f'- {n}: {msg}' for msg, n in counts.items()] or ['- none']

    Path(outputs['report']).write_text('\n'.join(lines) + '\n')


rmk.rules_from_current_module()
