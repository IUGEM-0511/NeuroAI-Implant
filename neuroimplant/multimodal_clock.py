"""Explicit shared-marker clock checks (no inferred missing signals or optimized lag)."""
import numpy as np

def clock_check(reference_s, sensor_s, tolerance_s=.01, min_markers=6):
    """Caller supplies independently matched same-event timestamps in seconds.
    Fit affine clock only on the early half, report residual on later markers.
    Not proof of physiological synchronization or acquisition latency.
    """
    x=np.asarray(sensor_s,float);y=np.asarray(reference_s,float)
    if x.ndim!=1 or y.shape!=x.shape or len(x)<min_markers or min_markers<6:
        raise ValueError('insufficient matched markers')
    if not np.isfinite(x).all() or not np.isfinite(y).all() or (np.diff(x)<=0).any() or (np.diff(y)<=0).any():
        raise ValueError('invalid marker time ordering')
    if not np.isfinite(tolerance_s) or tolerance_s<=0:raise ValueError('invalid tolerance')
    k=len(x)//2
    slope=float(np.dot(x[:k]-x[:k].mean(),y[:k]-y[:k].mean())/np.sum((x[:k]-x[:k].mean())**2))
    intercept=float(y[:k].mean()-slope*x[:k].mean())
    residual=y-(slope*x+intercept)
    return {'markers':len(x),'fit_markers':k,'validation_markers':len(x)-k,
            'slope':slope,'offset_s':intercept,'drift_ppm':(slope-1)*1e6,
            'fit_max_abs_s':float(np.abs(residual[:k]).max()),'validation_max_abs_s':float(np.abs(residual[k:]).max()),
            'validation_median_abs_s':float(np.median(np.abs(residual[k:]))),
            'tolerance_s':float(tolerance_s),'heldout_marker_pass':bool(slope>0 and np.abs(residual[k:]).max()<=tolerance_s)}

def time_axis_check(time_s,values,nominal_fs,tolerance_fraction=.05):
    """Explicit time-coordinate and signals; no synthetic interpolation or inferred alignment."""
    t=np.asarray(time_s,float);v=np.asarray(values,float)
    if t.ndim!=1 or v.ndim not in (1,2) or v.shape[0]!=len(t) or len(t)<2 or not np.isfinite(t).all() or (np.diff(t)<=0).any():
        raise ValueError('invalid explicit time axis')
    if not np.isfinite(nominal_fs) or nominal_fs<=0 or not 0<tolerance_fraction<1:raise ValueError('invalid sampling specification')
    dt=np.diff(t);expected=1/nominal_fs
    return {'samples':len(t),'finite_fraction':float(np.isfinite(v).mean()),
            'observed_median_hz':float(1/np.median(dt)),
            'steps_outside_tolerance':int(np.sum(np.abs(dt-expected)>expected*tolerance_fraction)),
            'max_gap_s':float(dt.max()),'start_s':float(t[0]),'end_s':float(t[-1])}
