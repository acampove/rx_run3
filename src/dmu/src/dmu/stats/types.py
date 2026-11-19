'''
Module meant to store types relevant for statistical analysis
'''

from enum      import StrEnum, auto
from .imports  import zfit

Fft = type[zfit.pdf.KDE1DimFFT]
Exc = type[zfit.pdf.KDE1DimExact]
# ---------------------------------------
class ToyStatistic(StrEnum):
    '''
    Enum meant to represent quantities associated to
    parameter in toy fits
    '''
    mean      = auto()
    '''Mean value of a toy distribution'''

    median    = auto ()
    '''Median value of a toy distribution'''

    pull      = auto()
    '''Mean value of pull distribution'''

    generated = auto()
    '''Parameter value used to generate toys'''
# ---------------------------------------
class ConstraintMode(StrEnum):
    '''
    Enum meant to describe what should be done
    with a constraint
    '''
    apply = auto()
    '''Standard use'''

    drop  = auto()
    '''Let parameters be unconstrained'''

    fix   = auto()
    '''Fix parameters to constraint mean'''
# ---------------------------------------
class ConstraintType(StrEnum):
    '''
    Used to label constraints
    '''
    gauss   = 'GaussianConstraint'
    poisson = 'PoissonConstraint'
# ---------------------------------------
class CorrectionImplementation(StrEnum):
    '''
    Enum meant to symbolize how a correction is
    implemented, e.g. as a weight, resolution, scale, etc
    '''
    scale = auto()
    reso  = auto()
    weight= auto()
# --------------------------
class Model(StrEnum):
    '''
    Enum meant to represent fitting models
    '''
    fermi_dirac = auto()
    ipatia      = auto()
    exp         = auto()
    hypexp      = auto()
    modexp      = auto()
    pol1        = auto()
    pol2        = auto()
    pol3        = auto()
    cbr         = auto()
    cbl         = auto()
    suj         = auto()
    gauss       = auto()
    dscb        = auto()
    voigt       = auto()
    qgauss      = auto()
    cauchy      = auto()
    # -------------------------------------
    @property
    def latex(self) -> str:
        '''
        Latex associated to fitting model
        '''
        match self:
            case Model.fermi_dirac:
                return 'Fermi-Dirac'
            case Model.ipatia:
                return 'Ipatia'
            case Model.exp:
                return 'Exponential'
            case Model.hypexp:
                return 'Hyperbolic exponential'
            case Model.modexp:
                return 'Modified exponential'
            case Model.pol1:
                return 'Polynomial $1^{st}$ order'
            case Model.pol2:
                return 'Polynomial $2^{nd}$ order'
            case Model.pol3:
                return 'Polynomial $3^{rd}$ order'
            case Model.cbr:
                return 'Crystal Ball (right)'
            case Model.cbl:
                return 'Crystal Ball (left)'
            case Model.suj:
                return 'Johnson SU'
            case Model.gauss:
                return 'Gaussian'
            case Model.dscb:
                return 'Double Crystal Ball'
            case Model.voigt:
                return 'Voigt'
            case Model.qgauss:
                return 'Quasi-Gaussian'
            case Model.cauchy:
                return 'Cauchy'
# --------------------------
class KDEModel(StrEnum):
    '''
    Enum meant to represent KDE PDFs
    '''
    KDE1DimFFT   = 'KDE1DimFFT'
    KDE1DimExact = 'KDE1DimExact'
    # -----------------------
    @property
    def cls(self) -> Fft | Exc:
        match self:
            case KDEModel.KDE1DimFFT:
                return zfit.pdf.KDE1DimFFT
            case KDEModel.KDE1DimExact:
                return zfit.pdf.KDE1DimExact
# --------------------------

