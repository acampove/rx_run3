'''
Module holding utility functions associated to systematics
'''
from typing import Any
import os
import pandas as pnd

from rx_common import Project
from rx_common import Qsq
from fitter    import ToySummary, Systematic
from pathlib   import Path

def collect_systematics() -> pnd.DataFrame:
    '''
    Returns dataframe with columns

    q2bin, project, systematic, value

    where the value is associated to a given systematic on rk or rkst, depending on the `project`
    where the value is the difference between the generated and the median, extracted from
    summary.json for each project, q2bin and systematic.
    The systematic is of the form (rk|rkst)_(channel)_(q2bin)
    '''
    ana_dir = Path(os.environ['ANADIR'])
    paths   = ana_dir.glob('toys/*/*/summary.json')

    data : dict[str,Any] = {'q2bin' : [], 'proj' : [], 'syst' : [], 'value' : []}
    for path in paths:
        summary = ToySummary.from_json(path = path)

        proj    = Project(summary.project)
        q2bin   = Qsq(path.parent.name.replace(f'{proj}_', ''))
        syst    = Systematic(path.parent.parent.name)
        info    = summary.root[f'{proj}_val']

        data['q2bin'].append(q2bin)
        data['proj' ].append(proj )
        data['syst' ].append(syst )
        data['value'].append(info.bias)

    return pnd.DataFrame(data)

