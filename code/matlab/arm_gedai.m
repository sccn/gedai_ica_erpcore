function [EEG, qc] = arm_gedai(EEG, lowcut, parallelize, nworkers)
% ARM_GEDAI - arm B of the study: GEDAI with its defaults
% (docs/parameters.md section 6).
%
% Usage:
%   >> [EEGB, qc] = arm_gedai(EEG, 0, true, 4);   % controlled comparison
%   >> [EEGB, qc] = arm_gedai(EEG, 0.1, true, 4); % native pipeline
%
% Inputs:
%   EEG         - continuous dataset (output of common_stream in the controlled arm)
%   lowcut      - GEDAI low-cut frequency in Hz: 0 in the controlled arm (the common
%                 stream has already filtered at 0.5 Hz), 0.1 (default) in the native one
%   parallelize - true (GEDAI default) or false (used only by the pilot check)
%   nworkers    - number of workers of the parallel pool
%
% Outputs:
%   EEG - cleaned dataset, same samples and channels, in GEDAI's own average reference
%   qc  - SENSAI, ENOVA, thresholds, runtime

if parallelize && isempty(gcp('nocreate'))
    parpool('Processes', nworkers); % started before the clock: not part of the runtime
end
nbchan = EEG.nbchan;
pnts   = EEG.pnts;
setname = EEG.setname;
study   = EEG.etc.study;

% every argument written out: threshold 'auto', 12 cycles per epoch, low-cut,
% precomputed leadfield, parallel, no figure, no epoch and no channel rejected, EEG,
% one threshold for the whole recording
tStart = tic;
[EEG, ~, sensai, sensaiBand, thresholdBand, meanEnova, enovaEpoch, ~, enovaBand, enovaChannel] = ...
    GEDAI(EEG, 'auto', 12, lowcut, 'precomputed', parallelize, false, Inf, Inf, 'eeg', Inf);
qc.seconds_total = toc(tStart);

if EEG.nbchan ~= nbchan || EEG.pnts ~= pnts || EEG.trials ~= 1
    error('arm_gedai:size', 'GEDAI changed the size of the data: %d by %d became %d by %d', nbchan, pnts, EEG.nbchan, EEG.pnts);
end
qc.lowcut_frequency            = lowcut;
qc.parallelize                 = parallelize;
qc.sensai_score                = sensai;
qc.sensai_score_per_band       = sensaiBand;
qc.artifact_threshold_per_band = thresholdBand;
qc.mean_enova                  = meanEnova;
qc.enova_per_band              = enovaBand;
qc.enova_per_channel           = enovaChannel;
qc.enova_per_epoch_median      = median(enovaEpoch(:), 'omitnan');
qc.enova_per_epoch_max         = max(enovaEpoch(:));
qc.reference_after             = EEG.ref;

EEG.etc.study = study;
EEG.etc.study.gedai = qc;
EEG.setname = [ setname ' GEDAI' ];
EEG.data = single(EEG.data);
