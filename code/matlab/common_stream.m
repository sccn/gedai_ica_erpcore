function [EEG, EOG, qc] = common_stream(EEG, upto, channelCriterion, firstReference)
% COMMON_STREAM - preprocessing shared by both arms, steps 2 to 10 of section 4 of
% docs/parameters.md. Every option is written out. Nothing here is tuned.
%
% Usage:
%   >> RAW = load_raw_recording(cfg, 'sub-001', 'P3');
%   >> [EEG, EOG, qc] = common_stream(RAW);
%   >> [EEG, EOG, qc] = common_stream(RAW, 'native'); % input of the native GEDAI pipeline
%
% Inputs:
%   EEG  - raw recording of load_raw_recording (33 channels, 1024 Hz)
%   upto - optional. 'all' (default): every step. 'native': steps 2 to 4 and the
%          high-pass of step 7 only (no DC removal, no reference, no clean_rawdata),
%          which is the input of the native GEDAI pipeline (docs/parameters.md
%          section 10). Used only by the diagnostics: 'dc' returns after step 5 (DC
%          removal), 'filter' after step 7 (high-pass).
%   channelCriterion - optional, correlation threshold of the bad-channel step.
%          Default 0.9, the frozen value. Another value is passed only by
%          loss_diagnostic.m, which counts channels, samples and events.
%   firstReference - optional, false leaves out the average reference of step 6, before
%          clean_rawdata. Default true, the frozen pipeline. False is passed only by
%          loss_diagnostic.m.
%
% Outputs:
%   EEG - the dataset both arms receive: scalp channels kept by clean_rawdata, 256 Hz,
%         0.5 Hz high-pass, bad segments removed, average reference computed with the
%         removed channels interpolated. EEG.etc.study holds the 30 original channel
%         locations (chanlocs30) and the kept-sample mask.
%   EOG - two bipolar channels (HEOG = HEOG_left - HEOG_right, VEOG = VEOG_lower - FP2,
%         from the unreferenced data), same filter, same samples as EEG
%   qc  - numbers for the quality check of the recording

if nargin < 2 || isempty(upto), upto = 'all'; end
if nargin < 3 || isempty(channelCriterion), channelCriterion = 0.9; end
if nargin < 4, firstReference = true; end
task   = EEG.etc.study.task;
qc.raw = struct('nbchan', EEG.nbchan, 'srate', EEG.srate, 'pnts', EEG.pnts, ...
    'duration_s', EEG.pnts / EEG.srate, 'n_events', numel(EEG.event));

% 2. monitor delay: 26 ms on the visual stimulus events only
shiftcodes = stimulus_codes(task);
isShifted  = ismember({ EEG.event.type }, shiftcodes);
for iEvent = find(isShifted)
    EEG.event(iEvent).latency = EEG.event(iEvent).latency + 0.026 * EEG.srate;
end
qc.n_events_shifted = sum(isShifted);

% 3. resampling to 256 Hz, default anti-aliasing filter of pop_resample
EEG = pop_resample(EEG, 256);

% 4. the three EOG channels are set aside: two bipolar channels from unreferenced data
iHL  = chan_index(EEG, 'HEOG_left');
iHR  = chan_index(EEG, 'HEOG_right');
iVL  = chan_index(EEG, 'VEOG_lower');
iFP2 = chan_index(EEG, 'FP2');
EOG  = pop_select(EEG, 'channel', [ iHL iVL ]);
EOG.data = [ EEG.data(iHL, :) - EEG.data(iHR, :); EEG.data(iVL, :) - EEG.data(iFP2, :) ];
EOG.chanlocs(1).labels = 'HEOG';
EOG.chanlocs(2).labels = 'VEOG';
EOG.chaninfo.removedchans = [];
EOG = eeg_checkset(EOG);
EEG = pop_select(EEG, 'nochannel', [ iHL iHR iVL ]);
EEG.chaninfo.removedchans = []; % from here on this list holds bad channels only
chanlocs30 = EEG.chanlocs;
if EEG.nbchan ~= 30, error('common_stream:channels', 'Expected 30 scalp channels, found %d', EEG.nbchan); end

if ~strcmp(upto, 'native') % the native GEDAI pipeline has neither step 5 nor step 6
    % 5. DC removal over the whole recording
    EEG = pop_rmbase(EEG, [], []);
    if strcmp(upto, 'dc'), return; end

    % 6. average reference of the 30 scalp channels
    if firstReference, EEG = pop_reref(EEG, []); end
end

% 7. 0.5 Hz high-pass (passband edge), default Hamming windowed sinc FIR of firfilt
[EEG, ~, b] = pop_eegfiltnew(EEG, 'locutoff', 0.5);
EOG = pop_eegfiltnew(EOG, 'locutoff', 0.5);
qc.highpass_order = numel(b) - 1;
if strcmp(upto, 'filter'), return; end
if strcmp(upto, 'native')
    if EEG.pnts ~= EOG.pnts, error('common_stream:eog', 'EOG and EEG do not have the same samples'); end
    qc.pnts          = EEG.pnts;
    qc.duration_s    = EEG.pnts / EEG.srate;
    qc.n_events_kept = sum(~strcmp({ EEG.event.type }, 'boundary'));
    EEG.etc.study.chanlocs30 = chanlocs30;
    return
end

% 8. bad channels, bad segments (ASR used to reject), bad windows
pntsBefore = EEG.pnts;
rng(20261126, 'twister');
EEG = pop_clean_rawdata(EEG, ...
    'FlatlineCriterion', 4, ...
    'ChannelCriterion', channelCriterion, ...
    'LineNoiseCriterion', 4, ...
    'Highpass', 'off', ...
    'BurstCriterion', 20, ...
    'BurstRejection', 'on', ...
    'Distance', 'Euclidian', ...
    'WindowCriterion', 0.25, ...
    'WindowCriterionTolerances', [-Inf 7], ...
    'ChannelCriterionMaxBadTime', 0.5, ...
    'NumSamples', 50, ...
    'BurstCriterionRefMaxBadChns', 0.075, ...
    'BurstCriterionRefTolerances', [-Inf 5.5], ...
    'MaxMem', 64);
if ~isfield(EEG.etc, 'clean_sample_mask')
    error('common_stream:asr', 'clean_rawdata returned no sample mask: ASR did not run (its errors are caught silently)');
end
mask = EEG.etc.clean_sample_mask;
if numel(mask) ~= pntsBefore || sum(mask) ~= EEG.pnts
    error('common_stream:mask', 'The sample mask of clean_rawdata does not match the data (%d of %d kept, %d samples left)', sum(mask), numel(mask), EEG.pnts);
end
keptLabels = { EEG.chanlocs.labels };
removed    = setdiff({ chanlocs30.labels }, keptLabels, 'stable');
qc.channel_criterion      = channelCriterion;
qc.first_reference        = firstReference;
qc.channels_removed       = removed;
qc.n_channels_kept        = EEG.nbchan;
qc.pnts_before_rejection  = pntsBefore;
qc.pnts_after_rejection   = EEG.pnts;
qc.percent_data_rejected  = 100 * (1 - mean(mask));
qc.duration_kept_s        = EEG.pnts / EEG.srate;

% the EOG channels keep exactly the same samples
intervals      = reshape(find(diff([ false mask false ])), 2, [])';
intervals(:,2) = intervals(:,2) - 1;
EOG = pop_select(EOG, 'point', intervals);
if EOG.pnts ~= EEG.pnts, error('common_stream:eog', 'EOG and EEG do not have the same samples'); end
qc.n_kept_segments = size(intervals, 1);
qc.kept_intervals  = intervals; % first and last kept sample of each segment, before the rejection

% 9. average reference again, the removed channels interpolated for the reference only
if isempty(removed)
    EEG = pop_reref(EEG, []); % nothing to interpolate: the same operation
else
    EEG = pop_reref(EEG, [], 'interpchan', []);
end
if ~isequal({ EEG.chanlocs.labels }, keptLabels)
    error('common_stream:reref', 'The channels changed in the second average reference');
end

% 10. rank, checked explicitly: K channels must give K - 1
covariance   = cov(double(EEG.data'));
qc.rank_eig  = sum(eig(covariance) > 1e-7);   % eigenvalues of the covariance above 1e-7
qc.rank_svd  = rank(double(EEG.data));         % MATLAB rank of the data
qc.rank      = min(qc.rank_eig, qc.rank_svd);  % the smaller one, as EEGLAB does
if qc.rank ~= EEG.nbchan - 1
    error('common_stream:rank', 'Rank %d (eigenvalues %d, rank() %d) for %d channels, expected %d', ...
        qc.rank, qc.rank_eig, qc.rank_svd, EEG.nbchan, EEG.nbchan - 1);
end

qc.n_events_kept        = sum(~strcmp({ EEG.event.type }, 'boundary'));
EEG.etc.study.chanlocs30 = chanlocs30;
EEG.etc.study.rank       = qc.rank;
eeglab_options;
qc.eeglab_options = struct('option_single', option_single, 'option_computeica', option_computeica, ...
    'option_scaleicarms', option_scaleicarms);

function codes = stimulus_codes(task)
% visual stimulus events, the only ones the monitor delays (docs/decisions.md, entry 1
% of November 26, 2026). The -99 event of N2pc is the stimulus that m4d recodes.
switch task
    case 'flankers', codes = { '11' '12' '21' '22' };
    case 'MMN',      codes = {};
    case 'N170',     codes = arrayfun(@(x) sprintf('%d', x), [ 1:80 101:180 ], 'UniformOutput', false);
    case 'N2pc',     codes = { '111' '112' '121' '122' '211' '212' '221' '222' '-99' };
    case 'N400',     codes = { '111' '112' '121' '122' '211' '212' '221' '222' };
    case 'P3',       codes = arrayfun(@(x) sprintf('%d', x), reshape((1:5)' * 10 + (1:5), 1, []), 'UniformOutput', false);
    otherwise, error('common_stream:task', 'Unknown task %s', task);
end

function index = chan_index(EEG, label)
index = find(strcmp({ EEG.chanlocs.labels }, label));
if numel(index) ~= 1, error('common_stream:channel', 'Channel %s not found once', label); end
