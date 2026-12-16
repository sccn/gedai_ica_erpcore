function EEG = load_raw_recording(cfg, subject, task)
% LOAD_RAW_RECORDING - read one raw ERP CORE recording of the NEMAR copy (nm000132).
%
% Usage:
%   >> EEG = load_raw_recording(cfg, 'sub-001', 'P3');
%
% Step 1 of the common stream (docs/parameters.md section 4, docs/decisions.md of
% November 27, 2026). pop_loadset cannot read these files: their header stores numbers
% as integers of several sizes. The header is read with load, every number is cast to
% double, event codes become text, the float32 data file is read directly, channel
% types come from channels.tsv and channel positions from electrodes.tsv (millimetres,
% coordinate system "EEGLAB": X to the nose, Y to the left ear, Z up). The events of
% the header are checked one by one against events.tsv.
%
% Inputs:
%   cfg     - structure of study_setup
%   subject - 'sub-001' to 'sub-040'
%   task    - 'flankers', 'MMN', 'N170', 'N2pc', 'N400' or 'P3'
%
% Output:
%   EEG - continuous EEGLAB dataset, 33 channels (30 EEG, 3 EOG), 1024 Hz, microvolts,
%         recording reference, event types as text ('201'), latencies in samples

folder = fullfile(cfg.data, subject, 'eeg');
base   = sprintf('%s_task-%s', subject, task);
S      = load('-mat', fullfile(folder, [ base '_eeg.set' ]), 'EEG');
RAW    = S.EEG;

EEG         = eeg_emptyset;
EEG.setname = base;
EEG.subject = subject;
EEG.nbchan  = double(RAW.nbchan);
EEG.trials  = double(RAW.trials);
EEG.pnts    = double(RAW.pnts);
EEG.srate   = double(RAW.srate);
EEG.xmin    = double(RAW.xmin);
EEG.xmax    = EEG.xmin + (EEG.pnts - 1) / EEG.srate;
EEG.ref     = 'common';
if EEG.trials ~= 1, error('load_raw_recording:epoched', '%s is not continuous', base); end

% data: float32, channels by points, the whole file and nothing more
fid = fopen(fullfile(folder, [ base '_eeg.fdt' ]), 'r', 'ieee-le');
if fid == -1, error('load_raw_recording:nodata', 'Cannot open the data file of %s', base); end
[EEG.data, count] = fread(fid, [ EEG.nbchan EEG.pnts ], 'float32=>single');
extra = fread(fid, 1, 'uint8');
fclose(fid);
if count ~= EEG.nbchan * EEG.pnts || ~isempty(extra)
    error('load_raw_recording:datasize', 'Data file of %s does not hold %d by %d values', base, EEG.nbchan, EEG.pnts);
end

% channels: labels of the header, types of channels.tsv, positions of electrodes.tsv
labels   = { RAW.chanlocs.labels };
chantab  = read_tsv(fullfile(folder, [ base '_channels.tsv' ]));
electab  = read_tsv(fullfile(folder, [ subject '_electrodes.tsv' ]));
if ~isequal(labels(:), chantab.name(:))
    error('load_raw_recording:channels', 'Channels of %s differ between the header and channels.tsv', base);
end
for iChan = 1:EEG.nbchan
    EEG.chanlocs(iChan).labels = labels{iChan};
    EEG.chanlocs(iChan).type   = chantab.type{iChan};
    iElec = find(strcmp(electab.name, labels{iChan}));
    xyz   = [ NaN NaN NaN ];
    if numel(iElec) == 1
        xyz = [ str2double(electab.x{iElec}) str2double(electab.y{iElec}) str2double(electab.z{iElec}) ];
    end
    if all(~isnan(xyz))
        EEG.chanlocs(iChan).X = xyz(1);
        EEG.chanlocs(iChan).Y = xyz(2);
        EEG.chanlocs(iChan).Z = xyz(3);
    else
        EEG.chanlocs(iChan).X = [];
        EEG.chanlocs(iChan).Y = [];
        EEG.chanlocs(iChan).Z = [];
    end
end
EEG.chanlocs = convertlocs(EEG.chanlocs, 'cart2all');
EEG.chaninfo.nosedir = '+X';

% events: code and sample of the header against events.tsv, row by row
evtab   = read_tsv(fullfile(folder, [ base '_events.tsv' ]));
nEvents = numel(RAW.event);
if nEvents ~= numel(evtab.value)
    error('load_raw_recording:events', '%s: %d events in the header, %d in events.tsv', base, nEvents, numel(evtab.value));
end
for iEvent = 1:nEvents
    code = RAW.event(iEvent).type;
    if ischar(code), code = str2double(code); end
    code    = double(code);
    latency = double(RAW.event(iEvent).latency);
    if code ~= str2double(evtab.value{iEvent}) || latency ~= str2double(evtab.sample{iEvent})
        error('load_raw_recording:events', '%s: event %d differs between the header (%g at %g) and events.tsv (%s at %s)', ...
            base, iEvent, code, latency, evtab.value{iEvent}, evtab.sample{iEvent});
    end
    EEG.event(iEvent).type     = sprintf('%d', code);
    EEG.event(iEvent).latency  = latency;
    EEG.event(iEvent).duration = 0;
end
EEG = eeg_checkset(EEG, 'eventconsistency');
EEG.etc.study.subject = subject;
EEG.etc.study.task    = task;

function tab = read_tsv(filename)
% READ_TSV - read a tab-separated file with one header line. Every column is returned
% as a cell array of text, in a structure whose fields are the column names.
lines = regexp(strtrim(fileread(filename)), '\r?\n', 'split');
names = regexp(lines{1}, '\t', 'split');
cells = cellfun(@(line) regexp(line, '\t', 'split'), lines(2:end), 'UniformOutput', false);
ncols = cellfun(@numel, cells);
if any(ncols ~= numel(names))
    error('load_raw_recording:tsv', '%s: a line does not have %d columns', filename, numel(names));
end
cells = vertcat(cells{:});
for iCol = 1:numel(names)
    tab.(matlab.lang.makeValidName(names{iCol})) = cells(:, iCol);
end
