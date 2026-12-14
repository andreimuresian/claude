# Copyright 1998-2024 Dassault Systemes Deutschland GmbH.

""" This module contains algorithms for calcuting the range map. """


import numpy as np
from scipy.fftpack import fft, ifft, fftfreq, fftshift, ifftshift
import scipy.signal.windows as windows
from cst.radar.physical_constants import c0
# fmcw
from scipy.signal import fftconvolve
from scipy.interpolate import interp1d
from cst.radar.fmcw_radar import distance_from_beat_frequency, uchirp_complex_centered


def zero_padd(y, N):
    """zero padd y by N time len(y) at lower and upper bound, respectively

    expected order y[-f],...,y[f]
    """
    if N == 0:
        return y
    ly = len(y)
    return np.pad(y, (N*ly, N*ly), mode='constant', constant_values=(0, 0))


def axis_extension(f, N):
    """linear extent sorted and homogeneous space array f by N time it length at lower and upper bound, respectively"""
    if N == 0:
        return f
    ly = len(f)
    df = f[1] - f[0]
    return np.arange(f[0] - df*N*ly, f[-1] + df*(N*ly+0.5), df)


def range_map_pulsed_radar(frequencies, Fpara, max_range, min_range=0, Nbins=256, window_order=16, Noversample=5):
    """calculate the range map for a given set of F-parameters by an windowed impulse

        Parameters
        ----------
        frequencies : array(float)
            frequencies for F-parameters, expect a homogeneous spacing
        Fparameters : array(complex)
            F-parameters, same order as frequencies
        max_range : float > 0
            maximum range
        min_range : float > 0 and min_range < max_range
            minimum range
        Nbins : int > 0
            number of range bins
        window_order : int >= 0
            order of Kaiser filter
        Noversample : int >= 1
            zero padding the F-parameter frequency data as [Noversample*len(Fpara),Fpara,Noversample*len(Fpara)]

        Returns
        -------
        tuple : (array, array)
            first array contains range axis, second array contains information to fill range tensor for specific
            sweep and specific channel
    """
    # ensure odd number of samples
    NfreqA = len(Fpara)
    NfreqA = NfreqA if np.mod(NfreqA, 2) != 0 else NfreqA - 1
    frequencies = frequencies[0:NfreqA]
    Fpara = Fpara[0:NfreqA]
    # center frequency
    imid = int(np.floor(NfreqA/2))
    f_asolver_mid = frequencies[imid]
    # demodulate spectrum by f_asolver_mid
    frequencies = frequencies - f_asolver_mid
    # windowing
    wndw = windows.kaiser(len(Fpara), window_order)
    Fpara = wndw*Fpara
    # zero padding to increase TD resolution
    Fpara = zero_padd(Fpara, Noversample)
    frequencies = axis_extension(frequencies, Noversample)
    # transform data to time domain
    ht = fftshift(ifft(ifftshift(Fpara)))
    t_asolver = fftshift(fftfreq(len(frequencies), frequencies[1] - frequencies[0]))
    range = c0*t_asolver/2
    # limit range to radar range
    brange = (range >= min_range) & (range <= max_range)
    range = range[brange]
    ht = ht[brange]
    t = t_asolver[brange]
    # binning by integration
    filter_size = int(np.ceil(len(ht)/Nbins))
    filter_size = filter_size + 1 if np.mod(filter_size, 2) == 0 else filter_size  # ensure odd number
    ht_conv = np.convolve(np.ones(filter_size)/filter_size, ht, mode='valid')  # integration by convolution
    start = int(filter_size/2)  # offset
    t_conv = t[start:len(ht_conv)+start]  # shifted time, for mode='valid'
    ht_conv = ht_conv[0:-1:filter_size]  # restrict to strided array with required data
    t_conv = t_conv[0:-1:filter_size]
    # ensure exact Nbins data size
    if len(ht_conv) != Nbins:
        if len(ht_conv) > Nbins:
            ht_conv = ht_conv[0:Nbins]
            t_conv = t_conv[0:Nbins]
        else:
            # zero padd
            Npad = Nbins - len(ht_conv)
            ht_conv = np.pad(ht_conv, (0, Npad), mode='constant', constant_values=(0, 0))
            dt_conv = t_conv[1] - t_conv[0]
            t_conv = np.arange(t_conv[0], t_conv[-1]+(Npad+0.5)*dt_conv, dt_conv)
    range_bins = c0*t_conv/2
    return (range_bins, ht_conv)


def range_map_from_channeltensor_pulsed_radar(channel_tensor, max_range,
                                              min_range=0, Nbins=256, window_order=16, Noversample=5):
    """transform the frequency dimension of the channel_tensor into a range dimension

        Parameters
        ----------
        channel_tensor : ChannelTensor object
                channel tensor carrying the information and correlatons of the received signal
        max_range : float > 0
                maximum range
        min_range : float > 0 and min_range < max_range
                minimum range
        Nbins : int > 0
                number of range bins
        window_order : int >= 0
                order of Kaiser filter
        Noversample : int >= 1
                zero padding the F-parameter frequency data as [Noversample*len(Fpara),Fpara,Noversample*len(Fpara)]

        Returns
        -------
        tuple : (array, 3D array)
            first array contains range axis, second array contains range tensor[isweep, ichannel, irange]

    """
    # assume equispaced frequency points !!!
    f = channel_tensor.get_frequencies()
    #
    ranges = np.zeros(Nbins)
    tensor = channel_tensor.get_tensor()
    range_tensor = np.zeros((tensor.shape[0],
                             tensor.shape[1],
                             Nbins),
                            dtype=np.complex128)
    for isw in range(0, tensor.shape[0]):  # sweeps
        for ic in range(0, tensor.shape[1]):  # channels
            F = tensor[isw, ic, :]
            ranges, range_tensor[isw, ic, :] = range_map_pulsed_radar(f, F, max_range, min_range, Nbins,
                                                                      window_order, Noversample)
    return (ranges, range_tensor)


def compute_analog_digital_converter(t, y, adc_t0, adc_t1, adc_dt, kind='linear'):
    """simple analog to digtial converter model for time samples using interpolation to calculate ADC signal

        Parameters
        ----------
        t: array(float)
            time axis data to sample by adc
        y: array(complex)
            signal to sample by adc
        adc_t0: float
            start time adc
        adc_t1: float
            end time adc
        kind: categorical str
            linear, quadratic, cubic

        Returns
        -------
        tuple: (t_adc, y_adc)
        t_adc: array(float)
            time axis adc
        y_adc:
            sampled signal

    """
    # restricted to relevant interval
    t0 = adc_t0 - 3*adc_dt
    t1 = adc_t1 + 3*adc_dt
    time_mask = np.logical_and(t >= t0, t <= t1)
    t_restricted = t[time_mask]
    y_restricted = y[time_mask]
    # prepare interpolation
    # note: interpol1d can't deal with complex data, hence, split into real and imag part
    ip_y_restricted_real = interp1d(t_restricted, np.real(y_restricted), kind=kind)
    ip_y_restricted_imag = interp1d(t_restricted, np.imag(y_restricted), kind=kind)
    # calculate signal at t_adc by point sampling
    t_adc = np.arange(adc_t0, adc_t1, adc_dt)
    y_adc = ip_y_restricted_real(t_adc) + 1j*ip_y_restricted_imag(t_adc)
    return (t_adc, y_adc)


def range_map_fmcw_radar(frequencies,
                         Fpara,
                         f0c,
                         f1c,
                         Tc,
                         adc_dt,
                         f_IF_cutoff=np.finfo(np.float64).max,
                         complex_mixer=True,
                         window_order=16,
                         Noversample=1,
                         raw_output=False):
    # ensure odd number of samples
    NfreqA = len(Fpara)
    NfreqA = NfreqA if np.mod(NfreqA, 2) != 0 else NfreqA - 1
    frequencies = frequencies[0:NfreqA]
    Fpara = Fpara[0:NfreqA]
    # center frequency
    imid = int(np.floor(NfreqA/2))
    f_asolver_mid = frequencies[imid]
    # demodulate spectrum by f_asolver_mid
    frequencies = frequencies - f_asolver_mid
    # windowing
    wndw = windows.kaiser(len(Fpara), window_order)
    Fpara = wndw*Fpara
    # zero padding to increase TD resolution
    Fpara = zero_padd(Fpara, Noversample)
    frequencies = axis_extension(frequencies, Noversample)
    # transform data to time domain
    ht = fftshift(ifft(ifftshift(Fpara)))
    t_asolver = fftshift(fftfreq(len(frequencies), frequencies[1] - frequencies[0]))
    t0_asolver = t_asolver[0]
    tend_asolver = t_asolver[-1]
    dt_asolver = t_asolver[1] - t_asolver[0]
    n_ext = 1*(int(Tc/(tend_asolver - t0_asolver)))+1
    #
    ht = zero_padd(ht, n_ext)
    t_asolver = axis_extension(t_asolver, n_ext)
    #
    fchirp_shift = (f0c + f1c)/2 - f_asolver_mid
    B = f1c - f0c
    chirpt = uchirp_complex_centered(t_asolver, fchirp_shift, B, Tc)
    yt = fftconvolve(ht, chirpt, mode='same')
    # formulation for IF data for mixer
    # spectrum > 2*f_asolver_mid already removed by analytical means
    yif = 0.5*np.conjugate(yt)*chirpt
    if (complex_mixer):
        yif = 0.5*np.conjugate(yt)*chirpt  # complex quadrature mixer
    else:
        yif = 0.5*np.real(np.conjugate(yt)*chirpt)  # real quadrature mixer
    Yif = fftshift(fft(yif))
    fif = fftshift(fftfreq(len(Yif), dt_asolver))
    if raw_output:
        # raw unfiltered high resolution output
        dist = distance_from_beat_frequency(fif, Tc, B)
        return (dist, Yif)
    # idealized low pass filtering of yif
    Yif[np.abs(fif) >= f_IF_cutoff] = 0
    yif_low_pass = ifft(ifftshift(Yif))
    # resampling modeling ADC
    t, yif_t = compute_analog_digital_converter(t_asolver, yif_low_pass, -Tc/2, Tc/2, adc_dt)
    Yif = fftshift(fft(yif_t))
    fif = fftshift(fftfreq(len(Yif), adc_dt))
    dist = distance_from_beat_frequency(fif, Tc, B)
    return (dist, Yif)


def range_map_from_channeltensor_fmcw_radar(channel_tensor, fmcw_radar, window_order=16, Noversample=5):
    """transform the frequency dimension of the channel_tensor into a range dimension

        Parameters
        ----------
        channel_tensor : ChannelTensor object
                channel tensor carrying the information and correlatons of the received signal
        fmcw_radar : FMCWRadar
                fmcw radar model parameters
        Noversample : int >= 1
                zero padding the F-parameter frequency data as [Noversample*len(Fpara),Fpara,Noversample*len(Fpara)]

        Returns
        -------
        tuple : (array, 3D array)
            first array contains range axis, second array contains range tensor[isweep, ichannel, irange]

    """
    # assume equispaced frequency points !!!
    f = channel_tensor.get_frequencies()
    #
    tensor = channel_tensor.get_tensor()
    f0c = fmcw_radar.get_chirp_inst_freq_f0()
    f1c = fmcw_radar.get_chirp_inst_freq_f1()
    Tc = fmcw_radar.get_chirp_length()
    adc_dt = fmcw_radar.get_adc_sampling_rate()
    f_IF_cutoff = fmcw_radar.get_low_pass_fmax()
    complex_mixer = fmcw_radar.is_complex_mixer()
    # preallocate tensor
    Nbins = len(np.arange(-Tc/2, Tc/2, adc_dt))
    range_tensor = np.zeros((tensor.shape[0],
                             tensor.shape[1],
                             Nbins),
                            dtype=np.complex128)
    # apply the FMCW RADAR algorithm to estimate the distances from the IF signal
    for isw in range(0, tensor.shape[0]):  # sweeps
        for ic in range(0, tensor.shape[1]):  # channels
            F = tensor[isw, ic, :]
            ranges, range_tensor[isw, ic, :] = range_map_fmcw_radar(f,
                                                                    F,
                                                                    f0c,
                                                                    f1c,
                                                                    Tc,
                                                                    adc_dt,
                                                                    f_IF_cutoff,
                                                                    complex_mixer,
                                                                    window_order,
                                                                    Noversample=1,
                                                                    raw_output=False)
    return (ranges, range_tensor)


def range_map_from_channeltensor_fmcw_radar_legacy(radar, channel_tensor, filter={}, debug=False):
    """
    transform the frequency dimension of the channel_tensor into a range dimension

    Parameters
    ----------
    radar : radar object
        radar object containing setup used for data generation as well as relevant parameters
    channel_tensor : ChannelTensor object
        channel tensor containing correlation information between the signals received at antennas

    Returns
    -------
    range_axis_vals : array(float)
        new nodes of range axis obtaining throgh transformation from frequency axis
    range_tensor : 3D-array(complex)
        new channel tensor with transformed range domain instead of frequency domain
    """
    tslow = radar.get_time()
    freq_slow = radar.get_freq()
    uslowt = radar.get_uslowt()
    uslowf = radar.get_uslowf()
    fMaxLowPass = radar.get_low_pass_fmax()
    f_asolver = channel_tensor.get_frequencies()
    # shift A-solver frequency
    freqA = f_asolver - radar.get_chirp_inst_freq_fc()
    # check chirp frequencies are within range of A-solver frequencies
    if (freqA[0] > freq_slow[0]):
        raise ValueError('lower frequency range mismatch {} vs {}'.format(freqA[0], freq_slow[0]))
    if (freqA[-1] < freq_slow[-1]):
        raise ValueError('upper frequency range mismatch {} vs {}'.format(freqA[-1], freq_slow[-1]))
    #
    #
    tensor = channel_tensor.get_tensor()
    range_tensor = np.zeros((tensor.shape[0],
                             tensor.shape[1],
                             radar.get_adc_time_samples().shape[0]),
                            dtype=np.complex128)
    for isweep in range(0, tensor.shape[0]):
        for ichannel in range(0, tensor.shape[1]):
            Fpara = tensor[isweep, ichannel, :]
            # interpolate shifted F-parameter to chirp frequencies
            # order the fft data 
            wndw = windows.kaiser(len(freqA), filter['order_tf']) if filter else np.ones(len(freqA))
            ip_H_re = interp1d(freqA, wndw*np.real(Fpara), kind='cubic')
            ip_H_im = interp1d(freqA, wndw*np.imag(Fpara), kind='cubic')
            ipH = ip_H_re(freq_slow) + 1j*ip_H_im(freq_slow)
            Ys = ipH*uslowf
            # revert order for FFT
            Ys = fftshift(Ys)
            ys = ifft(Ys)
            # calculate mixer signal already rejecting 2*fc parts of spectrum
            if (radar.is_complex_mixer()):
                yif = 0.5*np.conjugate(ys)*uslowt  # complex quadrature mixer
            else:
                yif = 0.5*np.real(np.conjugate(ys)*uslowt)  # real quadrature mixer
            wndw = windows.kaiser(len(yif), filter['order_prod']) if filter else np.ones(len(yif))
            Yif = fft(wndw*yif)
            f = fftfreq(len(Yif), tslow[1] - tslow[0])
            # ideal low pass of mixer signal
            Yif[np.abs(f) > fMaxLowPass] = 0
            # transform back to time domain and resample
            filtered_yif = ifft(Yif)
            ip_filtered_yif = interp1d(tslow, filtered_yif, kind='cubic')
            sampled_yif = ip_filtered_yif(radar.get_adc_time_samples())
            # now fourier transform
            wndw = windows.hamming(len(yif)) if filter else np.ones(len(yif))
            sampled_Yif = fftshift(fft(sampled_yif))
            f_map = fftshift(fftfreq(len(sampled_Yif), radar.get_adc_sampling_rate()))
            range_tensor[isweep, ichannel, :] = sampled_Yif
    range_axis_vals = radar.distance_from_beat_frequency(f_map)
    return (range_axis_vals, np.conjugate(range_tensor))


def range_map_from_channeltensor_fmcw_radar_legacy_v2(radar, channel_tensor, filter={}, debug=False):
    """
    transform the frequency dimension of the channel_tensor into a range dimension

    Parameters
    ----------
    radar : radar object
        radar object containing setup used for data generation as well as relevant parameters
    channel_tensor : ChannelTensor object
        channel tensor containing correlation information between the signals received at antennas

    Returns
    -------
    range_axis_vals : array(float)
        new nodes of range axis obtaining throgh transformation from frequency axis
    range_tensor : 3D-array(complex)
        new channel tensor with transformed range domain instead of frequency domain
    """
    #
    fMaxLowPass = radar.get_low_pass_fmax()
    Tc = radar.get_chirp_length()
    B = radar.get_chirp_band_width()

    def chirp(t):
        return uchirp_complex_centered(t, 0.0, B, Tc)

    # assume equispaced frequency points !!!
    f_asolver = channel_tensor.get_frequencies()
    freqA = f_asolver - radar.get_chirp_inst_freq_fc()
    #
    #
    tensor = channel_tensor.get_tensor()
    range_tensor = np.zeros((tensor.shape[0],
                             tensor.shape[1],
                             radar.get_adc_time_samples().shape[0]),
                            dtype=np.complex128)
    for isweep in range(0, tensor.shape[0]):
        for ichannel in range(0, tensor.shape[1]):
            Fpara = tensor[isweep, ichannel, :]
            # calculate padding
            dfA = freqA[1] - freqA[0]
            tA = fftfreq(len(Fpara), dfA)
            dtA = tA[1] - tA[0]
            NLength = 2*(len(Fpara) + int(Tc/dtA)) + 1
            Npad = NLength - len(Fpara)
            # interpolate windowed impulse response
            wndw = windows.kaiser(len(freqA), filter['order_tf']) if filter else np.ones(len(freqA))
            ht = ifft(wndw*Fpara)
            ht = np.pad(ht, (0, Npad), mode='constant', constant_values=(0, 0))
            # sample excitation signal
            t = fftfreq(len(ht), dfA)
            yt = chirp(t)
            dt = t[1] - t[0]
            # convolution via FFT
            yt_conv_ht = fftconvolve(ht, yt, mode='same')*dt
            # calculate mixer signal already rejecting 2*fc parts of spectrum
            if (radar.is_complex_mixer()):
                yif = 0.5*np.conjugate(yt_conv_ht)*chirp(t)  # complex quadrature mixer
            else:
                yif = 0.5*np.real(np.conjugate(yt_conv_ht)*chirp(t))  # real quadrature mixer
            # transform if signal back to FD
            wndw = windows.kaiser(len(yif), filter['order_prod']) if filter else np.ones(len(yif))
            Yif = fft(wndw*yif)
            fif = fftfreq(len(Yif), t[1] - t[0])
            # ideal low pass of mixer signal
            Yif[np.abs(fif) > fMaxLowPass] = 0
            # back to TD
            filtered_yif = ifft(Yif)
            # interpolate data
            ip_filtered_yif = interp1d(t, filtered_yif, kind='cubic')
            sampled_yif = ip_filtered_yif(radar.get_adc_time_samples())
            # now fourier transform
            wndw = windows.hamming(len(yif)) if filter else np.ones(len(yif))
            sampled_Yif = fftshift(fft(sampled_yif))
            f_map = fftshift(fftfreq(len(sampled_Yif), radar.get_adc_sampling_rate()))
            range_tensor[isweep, ichannel, :] = sampled_Yif
    range_axis_vals = radar.distance_from_beat_frequency(f_map)
    return (range_axis_vals, np.conjugate(range_tensor))
