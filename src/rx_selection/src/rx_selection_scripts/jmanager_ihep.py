'''
Script used to manage jobs in IHEP
'''

import time
import getpass
import subprocess
import tyro

from typing      import Final
from dataclasses import dataclass
from dmu         import LogStore

log=LogStore.add_logger('rx_selection:jmanager_ihep')

_STATUS_JOB_COLUMN : Final[int] = 5
'''Index of column in Condors printout showing the job status'''

_USER : Final[str] = getpass.getuser()
'''Username'''

_CONDOR_CMD : Final[list[str]] = ['hep_q', '-u', _USER]
'''Command needed to query user jobs'''

_SLEEP : Final[int] = 60
'''Number of seconds after releasing jobs when script will check again for held jobs'''
#------------------------------
@dataclass(frozen=True)
class Conf:
    '''
    Used to configure job management
    '''
    memory   : int
    '''Memory requested'''

    dry_run   : bool = False
    '''If true will stop before updating jobs'''

    level  : int = 20
    '''Log level'''

    keep_running : bool = False
    '''If true will start a monitoring loop to edit job and release periodically'''
#------------------------------
def _get_held_jobs() -> list[str]:
    output = subprocess.check_output(_CONDOR_CMD, text=True)
    l_line = output.splitlines()

    l_job_id = []
    for line in l_line[1:]:
        l_word = line.split()
        if len(l_word) <= _STATUS_JOB_COLUMN or l_word[_STATUS_JOB_COLUMN] != 'H':
            continue

        l_job_id.append(l_word[0])

    return l_job_id
#------------------------------
def _run_command(cfg : Conf, cmd : str, options : list[str]) -> None:
    if  cfg.dry_run:
        log.info(f'{cmd}, {options}')
        return

    log.debug(f'{cmd}, {options}')
    stat = subprocess.run([cmd] + options, check = False)

    if stat.returncode != 0:
        raise ValueError(f'Process returned exit status: {stat.returncode}')
#------------------------------
def _update_memory(cfg : Conf, held_jobs : list[str]) -> None:
    '''
    Will change jobs memory and release
    '''
    for job_id in held_jobs:
        try:
            _run_command(cfg, 'hep_edit'   ,  [job_id, '-m', str(cfg.memory)])
            _run_command(cfg, 'hep_release',  [job_id])
        except Exception as exc:
            raise ValueError(f'Failed to edit memory for: {job_id}') from exc
#------------------------------
def main():
    '''
    Script starts here
    '''
    cfg = tyro.cli(Conf)

    log.setLevel(cfg.level)

    while True:
        held_jobs = _get_held_jobs()

        if held_jobs:
            _update_memory(cfg = cfg, held_jobs = held_jobs)
        else:
            log.info('No held jobs found')

        if not cfg.keep_running:
            return

        time.sleep(_SLEEP)
#------------------------------
if __name__ == '__main__':
    main()
