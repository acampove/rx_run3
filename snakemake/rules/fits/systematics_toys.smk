import os

ENV      = 'rx_run3'
LOGDIR   = '/publicfs/ucas/user/campoverde/Jobs/snakemake'
PACDIR   = '/publicfs/ucas/user/campoverde/Packages/cal-rx-run3'
ANADIR   = '/publicfs/ucas/user/campoverde/Data'
HOME     = '/afs/ihep.ac.cn/users/c/campoverde'
NJOBS    = config['njobs']
NTOYS    = config['ntoys']
PROJECTS = config['projects']
Q2BINS   = config['q2bins']
SYST     = config['systematics']

def _get_outputs():
    paths = []
    for proj in PROJECTS:
        for q2bin in Q2BINS:
            for ijob in range(NJOBS):
                for syst in SYST:
                    path = f'{ANADIR}/systematics/{proj}_{syst}/{q2bin}_{ijob:03d}.parquet'
                    paths.append(path)

    return paths

rule all:
    input : _get_outputs()
rule toys:
    output : f'{ANADIR}/systematics/{{proj}}_{{syst}}/{{q2bin}}_{{ijob}}.parquet'
    wildcard_constraints:
        proj = '|'.join(PROJECTS),
        syst = '|'.join(SYST),
        q2bin= '|'.join(Q2BINS),
    log:
        prc = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}_{{syst}}.prc',
        err = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}_{{syst}}.err',
        out = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}_{{syst}}.out',
        LOG = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}_{{syst}}.log',
    params:
        LOGD = LOGDIR,
        pkg  = PACDIR,
        home = HOME,
        ntoys= NTOYS,
        env  = ENV,
    resources:
        htcondor_request_mem_mb = 5000,
        htcondor_request_disk_mb= 2000,
    shell :
        '''
        (
        export USER={params.env}
        export HOME={params.home}
        set +euo pipefail
        source {params.home}/.bashrc
        set -euo pipefail
        cd {params.pkg}

        pixi run --as-is rxfitter run-systematics-toys -S {wildcards.proj}_{wildcards.syst} -q {wildcards.q2bin} -p {wildcards.proj} -s {wildcards.ijob} -n {params.ntoys}
        ) > {log.prc} 2>&1

        JOBID=$(grep -m1 '^ClusterId' $_CONDOR_JOB_AD | awk '{{print $3}}')
        ln -s {params.LOGD}/$JOBID.err {log.err} || true
        ln -s {params.LOGD}/$JOBID.out {log.out} || true
        ln -s {params.LOGD}/$JOBID.log {log.LOG} || true
        '''
