function res = loss_diagnostic(subject, task, cfg, firstReference)
% LOSS_DIAGNOSTIC - channels, data and events that the common stream removes from one
% recording, for the three channel correlation thresholds put to the senior author on issue 4 (0.9,
% the frozen value, 0.85 and 0.8). Everything else is the frozen common stream. It
% counts channels, samples and events only: no ICA, no GEDAI, no ERP, no decoding.
%
% Usage (on the compute server, through code/run_matlab.sh):
%   >> loss_diagnostic('sub-001', 'P3');
%
% Inputs:
%   subject - 'sub-001' to 'sub-040'
%   task    - 'flankers', 'MMN', 'N170', 'N2pc', 'N400' or 'P3'
%   cfg     - optional, output of study_setup (run_batch.m calls it once for all)
%   firstReference - optional, default true. False counts the same pipeline without
%             the average reference that precedes clean_rawdata (step 6), for 0.9 and
%             0.85, and writes <subject>_task-<task>_loss_noreference.json.
%
% Output, also written to <root>/derivatives/diagnostic/<subject>_task-<task>_loss.json:
%   res - events of the raw file, and per threshold the channels removed, the
%         percentage of data rejected, the rank and the events left. A step that stops
%         (the rank check, for instance) is recorded with its message.

if nargin < 3 || isempty(cfg), cfg = study_setup(); end
if nargin < 4, firstReference = true; end
base   = sprintf('%s_task-%s', subject, task);
outdir = fullfile(cfg.derivatives_native, 'diagnostic');
if ~exist(outdir, 'dir'), mkdir(outdir); end

RAW = load_raw_recording(cfg, subject, task);
res.subject    = subject;
res.task       = task;
res.events_raw = count_events(RAW);
criteria = [ 0.9 0.85 0.8 ];
suffix   = '_loss.json';
if ~firstReference
    criteria = [ 0.9 0.85 ];
    suffix   = '_loss_noreference.json';
end
res.first_reference = firstReference;
for iCrit = 1:numel(criteria)
    one = struct('channel_criterion', criteria(iCrit), 'error', '');
    try
        [~, EEG, ~, qc] = evalc('common_stream(RAW, ''all'', criteria(iCrit), firstReference)');
        one.n_channels_removed    = numel(qc.channels_removed);
        one.channels_removed      = qc.channels_removed;
        one.percent_data_rejected = qc.percent_data_rejected;
        one.duration_kept_s       = qc.duration_kept_s;
        one.n_kept_segments       = qc.n_kept_segments;
        one.rank                  = qc.rank;
        one.events_kept           = count_events(EEG);
        % events and boundaries of the cleaned data, to count the epochs that fit
        % inside one kept segment (code/python/loss_table.py)
        one.pnts                  = EEG.pnts;
        one.event_type            = { EEG.event.type };
        one.event_latency         = [ EEG.event.latency ];
    catch err
        one.error = err.message;
    end
    res.criterion{iCrit} = one;
    if isempty(one.error)
        fprintf('%s corr %.2f: %d channels removed, %.1f%% of data rejected\n', base, criteria(iCrit), one.n_channels_removed, one.percent_data_rejected);
    else
        fprintf('%s corr %.2f: STOPPED, %s\n', base, criteria(iCrit), one.error);
    end
end
fid = fopen(fullfile(outdir, [ base suffix ]), 'w');
fwrite(fid, jsonencode(res, 'PrettyPrint', true));
fclose(fid);
