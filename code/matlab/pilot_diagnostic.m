function pilot_diagnostic(recordings)
% PILOT_DIAGNOSTIC - how many channels and how much data clean_rawdata removes, on a
% few recordings, for the pilot report (issue 4). It counts channels and samples only:
% no ERP, no decoding, no comparison of the two arms.
%
% Usage (on the compute server):
%   >> pilot_diagnostic({ 'sub-001' 'P3'; 'sub-002' 'P3' });
%
% For each recording: the frozen common stream (channels removed, percentage of data
% rejected), then the bad-channel stage alone with other settings, to see which
% criterion removes the channels: correlation alone, line noise alone, lower
% correlation thresholds, and the same without the average reference that precedes
% clean_rawdata in this study. Writes results/qc/pilot/channel_diagnostic.json.

cfg  = study_setup();
repo = fileparts(fileparts(fileparts(which('study_setup'))));
out  = struct([]);
for iRec = 1:size(recordings, 1)
    subject = recordings{iRec, 1};
    task    = recordings{iRec, 2};
    RAW     = load_raw_recording(cfg, subject, task);
    res     = struct('subject', subject, 'task', task);

    % the frozen common stream
    [~, ~, ~, qc] = evalc('common_stream(RAW)');
    res.frozen_n_channels_removed    = numel(qc.channels_removed);
    res.frozen_channels_removed      = qc.channels_removed;
    res.frozen_percent_data_rejected = qc.percent_data_rejected;

    % bad-channel stage alone, on the data as they enter clean_rawdata
    [~, FILT]  = evalc('common_stream(RAW, ''filter'')');
    [~, NOREF] = evalc('common_stream(RAW, ''dc'')');
    [~, NOREF] = evalc('pop_eegfiltnew(NOREF, ''locutoff'', 0.5)');
    variants = { 'reref_corr090_line4'    FILT  0.90 4
                 'reref_corr090_lineoff'  FILT  0.90 100
                 'reref_corroff_line4'    FILT  0    4
                 'reref_corr085_line4'    FILT  0.85 4
                 'reref_corr080_line4'    FILT  0.80 4
                 'noreref_corr090_line4'  NOREF 0.90 4
                 'noreref_corr085_line4'  NOREF 0.85 4
                 'noreref_corr080_line4'  NOREF 0.80 4 };
    for iVar = 1:size(variants, 1)
        EEG = variants{iVar, 2};
        [~, EEG] = evalc('clean_flatlines(EEG, 4)');
        labels = { EEG.chanlocs.labels };
        [~, ~, removedMask] = evalc('clean_channels(EEG, variants{iVar, 3}, variants{iVar, 4}, [], 0.5, 50)');
        res.([ variants{iVar, 1} '_n' ])      = sum(removedMask) + 30 - numel(labels);
        res.([ variants{iVar, 1} '_labels' ]) = labels(removedMask);
    end
    fprintf('%s %s: frozen %d channels removed, %.1f%% of data rejected. corr 0.90 only %d, line only %d, corr 0.85 %d, corr 0.80 %d. Without the reference before: 0.90 %d, 0.85 %d, 0.80 %d\n', ...
        subject, task, res.frozen_n_channels_removed, res.frozen_percent_data_rejected, res.reref_corr090_lineoff_n, res.reref_corroff_line4_n, ...
        res.reref_corr085_line4_n, res.reref_corr080_line4_n, res.noreref_corr090_line4_n, res.noreref_corr085_line4_n, res.noreref_corr080_line4_n);
    if isempty(out), out = res; else, out(end + 1) = res; end %#ok<AGROW>
end
qcdir = fullfile(repo, 'results', 'qc', 'pilot');
if ~exist(qcdir, 'dir'), mkdir(qcdir); end
fid = fopen(fullfile(qcdir, 'channel_diagnostic.json'), 'w');
fwrite(fid, jsonencode(out, 'PrettyPrint', true));
fclose(fid);
fprintf('PILOT_DIAGNOSTIC_DONE\n');
