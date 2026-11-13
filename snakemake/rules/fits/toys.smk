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
outputs  = [ f'{ANADIR}/systematics/nominal/{proj}_{q2bin}_{ijob:03d}.parquet' for ijob in range(NJOBS) for q2bin in Q2BINS for proj in PROJECTS ]

rule all:
    input : outputs
rule toys:
    output : f'{ANADIR}/systematics/nominal/{{proj}}_{{q2bin}}_{{ijob}}.parquet'
    log:
        prc = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}.prc',
        err = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}.err',
        out = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}.out',
        LOG = f'{LOGDIR}/{{proj}}_{{q2bin}}_{{ijob}}.log',
    params:
        LOGD = LOGDIR,
        pkg  = PACDIR,
        home = HOME,
        ntoys= NTOYS,
        env  = ENV,
    resources:
        htcondor_request_mem_mb = 6000,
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

        pixi run --as-is rxfitter run-toys -q {wildcards.q2bin} -s {wildcards.ijob} -n {params.ntoys} -p {wildcards.proj}
        ) > {log.prc} 2>&1

        JOBID=$(grep -m1 '^ClusterId' $_CONDOR_JOB_AD | awk '{{print $3}}')
        ln -s {params.LOGD}/$JOBID.err {log.err} || true
        ln -s {params.LOGD}/$JOBID.out {log.out} || true
        ln -s {params.LOGD}/$JOBID.log {log.LOG} || true
        '''
