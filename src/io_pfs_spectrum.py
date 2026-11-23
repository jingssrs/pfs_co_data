import os
import numpy as np
import matplotlib.pyplot as plt
from astropy.io import fits
from astropy.table import Table, Column
from astropy.table import join
from astropy.table import vstack
from pathlib import Path

from lsst.daf.butler import Butler
from pfs.datamodel import TargetType
from pfs.datamodel import FiberStatus

from pfs.datamodel.pfsTargetSpectra import PfsTargetSpectra
from pfs.datamodel import PfsCoZCandidates, PfsZCandidates

from IPython.display import clear_output
from scipy.ndimage import uniform_filter1d
from scipy.ndimage import gaussian_filter1d
from scipy.ndimage import median_filter
from scipy import ndimage

import yaml
from pfs.datamodel.masks import MaskHelper


def _get_flags(metadataRow):
    metadata_tmp = yaml.load(
                    # This complicated conversion is required in order to preserve the newlines
                    "".join(np.char.decode(metadataRow['metadata'].astype("S"))),
                    Loader=yaml.SafeLoader,
                )
    flags = MaskHelper.fromFitsHeader(metadata_tmp, strip=True)
    return flags

def read_spectrum_from_pfsCoadds_fits(filename):
    hdul = fits.open(filename)
    objId = hdul['TARGET'].data['objId']
    wavelength = hdul['WAVELENGTH'].data
    flux = hdul['FLUX'].data
    mask = hdul['MASK'].data
    metadata = hdul['METADATA'].data
    variance = hdul['COVAR'].data['row_0']
    pfscoadd = dict()
    pfscoadd['objid'] = objId
    pfscoadd['wavelength'] = wavelength
    pfscoadd['flux'] = flux
    pfscoadd['mask'] = mask
    pfscoadd['metadata'] = metadata
    pfscoadd['variance'] = variance

    return pfscoadd

def get_spectrum_pfsCoadds_fits(pfscoadds, objid):
    idx = np.where(pfscoadds['objid'] == objid)[0]
    if len(idx) == 0:
        raise KeyError(f'objid={objid} not found in this pfsCoadd file')

    index = int(idx[0])
    metadataRow = pfscoadds['metadata'][index]
    flags = _get_flags(metadataRow)

    bad_bits = flags.get('BAD', 'CR', 'SAT', 'NO_DATA')
    mask_row = np.asarray(pfscoadds['mask'][index])
    good = (mask_row & bad_bits) == 0

    wave_all = np.asarray(pfscoadds['wavelength'])
    # Some files store wavelength as global 1D grid, others as per-object 2D arrays.
    if wave_all.ndim == 1:
        wavelength = np.asarray(wave_all[good], dtype=float)
    else:
        wavelength = np.asarray(wave_all[index][good], dtype=float)

    flux_row = np.asarray(pfscoadds['flux'][index])
    var_row = np.asarray(pfscoadds['variance'][index])

    flux = np.asarray(flux_row[good], dtype=float)
    var = np.asarray(var_row[good], dtype=float)
    noise = np.sqrt(np.clip(var, 0.0, None))

    return wavelength, flux, noise


def _good_mask(pfsObject):
    return ~(pfsObject.mask & pfsObject.flags.get("BAD", "CR", "SAT", "NO_DATA") != 0)


def get_pfsobject(
    butler,
    combination,
    cat_id,
    object_id,
    gr_id
):
    """Return (pfsObject) for one (object_id, gr_id)."""
    pfsCoadd = butler.get(
        "pfsCoadd",
        combination=combination,
        cat_id=int(cat_id),
        obj_group=int(gr_id),
    )

    pfsObject = pfsCoadd[int(cat_id), int(object_id)]

    return pfsObject


def get_spectrum_pfsObject(
    butler,
    combination,
    cat_id,
    object_id,
    gr_id
):
    '''
    Return wavelength, flux, noise for one (object_id, gr_id).
    '''
    pfsObject = get_pfsobject(butler, combination, cat_id, object_id, gr_id)
    good = _good_mask(pfsObject)
    wavelength = np.asarray(pfsObject.wavelength[good], dtype=float)
    flux = np.asarray(pfsObject.flux[good], dtype=float)
    var = np.asarray(pfsObject.variance[good], dtype=float)
    noise = np.sqrt(np.clip(var, 0.0, None))

    return wavelength, flux, noise

