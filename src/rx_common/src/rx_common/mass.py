'''
Module holding Mass class
'''
from enum      import StrEnum, auto
from dmu.stats import zfit
from functools import cached_property

from .qsq      import Qsq
from .project  import Project
from .trigger  import Trigger

zobs = zfit.Space
# -----------------------------------
class Mass(StrEnum):
    '''
    Class meant to represent variables found in ROOT trees

    Attributes
    -----------------
    lb/b         : Lambda/B meson mass
    lb/b_dtf_jpsi: Lambda/B meson mass with DTF constraint on Jpsi mass
    b_bcor       : B meson mass with brem corrected electrons
    b_bcor_smr   : B meson mass with brem correction and smearing

    Attributes for MisID
    -----------------
    b_bcorr_pipi : B meson mass with electrons reconstructed as pions
    b_bcorr_kk   : B meson mass with electrons reconstructed as kaons
    '''
    # --------------------------
    bd_ee        = auto()
    r'''B0 mass ($K^+\pi^-e^+e^-$)'''

    bp_ee        = auto()
    r'''B+ mass ($K^+e^+e^-$)'''

    bd_mm        = auto()
    r'''B0 mass ($K^+\pi^-\mu^+\mu^-$)'''

    bp_mm        = auto()
    r'''B+ mass ($K^+\mu^+\mu^-$)'''

    bp_bcor_ee   = auto()
    r'''B+ mass with brem corrected electrons ($K^+e^+e^-$)'''

    bd_bcor_ee   = auto()
    r'''B0 mass with brem corrected electrons ($K^+\pi^-e^+e^-$)'''
    # --------------------------
    bp_dtf_jpsi  = auto()
    '''B+ mass with DTF constraint on Jpsi mass'''
    bp_dtf_psi2  = auto()
    '''B+ mass with DTF constraint on psi2S mass'''
    bp_bcor_smr  = auto()
    '''B+ mass with brem correction and smearing'''
    bp_kk        = auto()
    '''B+ mass with electrons reconstructed as kaons'''
    bp_pipi      = auto()
    '''B+ mass with electrons reconstructed as pions'''

    bd_dtf_jpsi  = auto()
    '''B0 mass with DTF constraint on Jpsi mass'''
    bd_dtf_psi2  = auto()
    '''B0 mass with DTF constraint on psi2S mass'''
    bd_bcor_smr  = auto()
    '''B0 mass with brem correction and smearing'''
    bd_kk        = auto()
    '''B0 mass with electrons reconstructed as kaons'''
    bd_pipi      = auto()
    '''B0 mass with electrons reconstructed as pions'''
    # ------------------------------------
    # Swap masses
    # ------------------------------------
    swp_kpimm_kmmpi  = auto()
    '''Mass of muon-pion pair for Kpimumu final states where
    pion and muon are swapped and pion is given muon
    mass hypothesis'''

    swp_kpimm_mpimk = auto()
    '''Mass of muon-kaon pair for Kpimumu final states where
    kaon and muon are swapped and kaon is given muon
    mass hypothesis'''

    swp_kmm_mkm  = auto()
    '''Mass of Kmu pair for Kmumu final states where
    kaon and muon are swapped and kaon is given muon
    mass hypothesis'''
    # ------------------------------
    @property
    def branch_name(self) -> str:
        '''
        Branch name in ROOT trees
        '''
        match self:
            case Mass.bp_ee | Mass.bd_ee | Mass.bp_mm | Mass.bd_mm:
                return 'B_M'
            case Mass.bp_dtf_jpsi | Mass.bd_dtf_jpsi:
                return 'B_const_mass_M'
            case Mass.bp_dtf_psi2 | Mass.bd_dtf_psi2:
                return 'B_const_mass_psi2S_M'
            case Mass.bp_bcor_ee | Mass.bd_bcor_ee:
                return 'B_Mass'
            case Mass.bp_bcor_smr | Mass.bd_bcor_smr:
                return 'B_Mass_smr'
            case Mass.bp_kk | Mass.bd_kk:
                return 'B_Mass_hdkk'
            case Mass.bp_pipi | Mass.bd_pipi:
                return 'B_Mass_hdpipi'
            case Mass.swp_kmm_mkm:
                return 'swp_jpsi_misid_mass_swp'
            case Mass.swp_kpimm_kmmpi:
                return 'swp_jpsi_misid_pion_mass_swp'
            case Mass.swp_kpimm_mpimk:
                return 'swp_jpsi_misid_kaon_mass_swp'
    # ------------------------------
    @classmethod
    def dtf_from_qsq(cls, qsq : Qsq, project : Project) -> 'Mass':
        '''
        Parameters
        -----------------
        qsq    : q2-bin
        project: E.g. rk or rkst

        Returns
        -----------------
        DTF mass type for given q2-bin
        '''
        is_rk   = project == Project.rk
        is_rkst = project == Project.rkst

        is_jpsi = qsq == Qsq.jpsi
        is_psi2 = qsq == Qsq.psi2

        if is_rk and is_jpsi:
            return Mass.bp_dtf_jpsi

        if is_rk and is_psi2:
            return Mass.bp_dtf_psi2

        if is_rkst and is_jpsi:
            return Mass.bd_dtf_jpsi

        if is_rkst and is_psi2:
            return Mass.bd_dtf_psi2

        raise ValueError(f"Unsupported project {project} and qsq {qsq}")
    # ------------------------------
    @classmethod
    def raw_from_trigger(cls, trigger : Trigger) -> 'Mass':
        '''
        Parameters
        -----------------
        trigger: E.g. rk_mm_os

        Returns
        -----------------
        Raw mass type for given trigger
        '''
        if trigger == Trigger.rk_ee_os:
            return Mass.bp_bcor_ee

        if trigger == Trigger.rkst_ee_os:
            return Mass.bd_bcor_ee

        if trigger == Trigger.rk_mm_os:
            return Mass.bp_mm

        if trigger == Trigger.rkst_mm_os:
            return Mass.bd_mm

        raise ValueError(f'Invalid trigger: {trigger}')
    # ------------------------------
    @property
    def is_dtf(self) -> bool:
        '''
        True if it is a mass with DTF constraints
        '''
        return '_dtf_' in self.name
    # ------------------------------
    @property
    def smeared_version(self) -> 'Mass':
        '''
        Smeared version of mass
        '''
        if self.name.endswith('_smr'):
            raise ValueError(f'Current mass is already smeared: {self.name}')

        smeared_name = f'{self.name}_smr'

        try:
            mass = Mass[smeared_name]
        except Exception as exc:
            raise ValueError(f'Cannot find mass: {smeared_name}') from exc

        return mass
    # ------------------------------
    @cached_property
    def obs(self) -> zobs:
        '''
        zfit observable associated with mass
        '''
        obs = zfit.Space(
            obs    = self.latex,
            label  = self.name,
            limits = self.limits)

        return obs
    # ------------------------------
    @property
    def latex(self) -> str:
        '''
        Latex string, for x-axis label
        '''
        match self:
            # ------------
            # Swap masses
            # ------------
            case Mass.swp_kmm_mkm:
                return r'$M(K_{\to\ell},\ell)$'
            case Mass.swp_kpimm_kmmpi:
                return r'$M(\pi^+_{\to\mu^+}\mu^-)$'
            case Mass.swp_kpimm_mpimk:
                return r'$M(K^+_{\to\mu^+}\mu^-)$'
            # ------------
            # B+
            # ------------
            case Mass.bp_ee:
                return r'$M(K^+e^+e^-)$'
            case Mass.bp_mm:
                return r'$M(K^+\mu^+\mu^-)$'
            case Mass.bp_dtf_jpsi:
                return r'$M_{DTF}^{J/\psi}(B^+)$'
            case Mass.bp_dtf_psi2:
                return r'$M_{DTF}^{\psi(2S)}(B^+)$'
            case Mass.bp_bcor_ee:
                return r'$M^{corr}(K^+e^+e^-)$'
            case Mass.bp_bcor_smr:
                return r'$M^{corr,smr}(K^+e^+e^-)$'
            case Mass.bp_kk:
                return r'$M(K^+e^+_{\to K^+}e^-{\to K^-})$'
            case Mass.bp_pipi:
                return r'$M(K^+e^+_{\to \pi^+}e^-{\to\pi^-})$'
            # ------------
            # B0
            # ------------
            case Mass.bd_ee:
                return r'$M(K^+\pi^-e^+e^-)$'
            case Mass.bd_mm:
                return r'$M(K^+\pi^-\mu^+\mu^-)$'
            case Mass.bd_dtf_jpsi:
                return r'$M_{DTF}^{J/\psi}(B^0)$'
            case Mass.bd_dtf_psi2:
                return r'$M_{DTF}^{\psi(2S)}(B^0)$'
            case Mass.bd_bcor_ee:
                return r'$M^{corr}(K^+\pi^-e^+e^-)$'
            case Mass.bd_bcor_smr:
                return r'$M^{corr,smr}(K^+\pi^-e^+e^-)$'
            case Mass.bd_kk:
                return r'$M(K^+\pi^-e^+_{\to K^+}e^-_{\to K^-})$'
            case Mass.bd_pipi:
                return r'$M(K^+\pi^-e^+_{\to \pi^+}e^-_{\to \pi^-})$'
    # ------------------------------
    @property
    def limits(self) -> tuple[float,float]:
        '''
        Range used for observable limits
        '''
        match self:
            # ------------
            # Swap masses
            # ------------
            case Mass.swp_kmm_mkm | Mass.swp_kpimm_mpimk | Mass.swp_kpimm_kmmpi:
                return 2600, 3300
            # ------------
            # B+
            # ------------
            case Mass.bp_ee:
                return 4600, 7000
            case Mass.bp_mm:
                return 5150, 5850
            case Mass.bp_dtf_jpsi:
                return 5080, 5680
            case Mass.bp_dtf_psi2:
                return 5150, 5850
            case Mass.bp_bcor_ee:
                return Mass.bp_ee.limits
            case Mass.bp_bcor_smr:
                return Mass.bp_ee.limits
            case Mass.bp_kk:
                return 4800, 6500
            case Mass.bp_pipi:
                return Mass.bp_kk.limits
            # ------------
            # B0
            # ------------
            case Mass.bd_ee:
                return 4600, 7000
            case Mass.bd_mm:
                return 5150, 5850
            case Mass.bd_dtf_jpsi:
                return 5080, 5680
            case Mass.bd_dtf_psi2:
                return 5150, 5850
            case Mass.bd_bcor_ee:
                return Mass.bd_ee.limits
            case Mass.bd_bcor_smr:
                return Mass.bd_ee.limits
            case Mass.bd_kk:
                return 4800, 6500
            case Mass.bd_pipi:
                return Mass.bd_kk.limits
# ------------------------------
class MassDef(StrEnum):
    '''Meant to represent way in which
    masses were calculated'''

    default = auto()
    '''No correction applied on top of what DaVinci does'''

    brem_corr = auto()
    '''From electrons to which custom brem recovery was applied
    needed in 2024 data'''
    # ---------------------
    def mass_from_trigger(self, trigger : Trigger) -> Mass:
        '''
        Parameters
        ---------------
        trigger: Hlt2 trigger

        Returns
        ---------------
        Specific version of mass associated to both this MassDef and the passed trigger
        '''
        if trigger.is_muon and self == MassDef.default and trigger.project == Project.rk:
            return Mass.bp_mm

        if trigger.is_muon and self == MassDef.default and trigger.project == Project.rkst:
            return Mass.bd_mm

        if trigger.is_muon:
            raise ValueError(f'Invalid trigger {trigger} for mass definition {self}')

        if trigger.is_electron and self == MassDef.default and trigger.project == Project.rk:
            return Mass.bp_ee

        if trigger.is_electron and self == MassDef.default and trigger.project == Project.rkst:
            return Mass.bd_ee

        if trigger.is_electron and self == MassDef.brem_corr and trigger.project == Project.rk:
            return Mass.bp_bcor_ee

        if trigger.is_electron and self == MassDef.brem_corr and trigger.project == Project.rkst:
            return Mass.bd_bcor_ee

        raise ValueError(f'Invalid trigger/mass definition combination: {trigger}/{self}')
# -----------------------------------
